import json
import logging
import yaml
import os
import re
from typing import List, Dict, Any, Optional, Tuple, Set
from skills.registry import skill_registry
from models.silicon_flow import SiliconFlowModel
from utils.context_manager import ContextManager

logger = logging.getLogger("miniClaw.Runner")

# ReAct 正则解析器
REACT_PATTERNS = {
    "thought": r"Thought:\s*(.*?)\n",
    "action": r"Action:\s*([a-zA-Z0-9_.]+)\s*",
    "action_input": r"Action Input:\s*(?:(?:```(?:json)?\s*)?(\{.*?\})(?:\s*```)?)",
    "final_answer": r"Final Answer:\s*(.*)",
}


class ReActAgentEngine:
    """
    【升级版】多智能体动态编排引擎 (v2.7.3)
    核心修复：
    1. 【关键】严禁将系统级异常（如 LLM 连接失败）写入上下文历史。避免污染对话状态。
    2. 【优化】工具执行错误仍以 Observation 形式返回给 LLM（以便其自我修正），但格式标准化。
    3. 【健壮性】当 LLM 调用彻底失败时，直接中断当前 Agent 循环并返回干净错误信息，不强行继续。
    """

    def __init__(self, session_id: str, config_path: str = "config/agents.yaml", max_iterations: int = 10,
                 max_agent_switches: int = 10):
        self.session_id = session_id
        self.config_path = config_path
        self.max_iterations = max_iterations
        self.max_agent_switches = max_agent_switches
        self.agents_config = {}
        self.contexts: Dict[str, ContextManager] = {}
        self.global_history: List[Dict] = []
        self.default_agent = None
        self.llm = SiliconFlowModel()

        self.agent_tools_cache: Dict[str, List[Dict]] = {}

        self._load_config()
        self._init_contexts()
        self._router_prompt_template = self._build_router_prompt_template()
        self.orchestrator_prompt = self._build_orchestrator_prompt()

        logger.info(f"✅ [ReAct Engine v2.7.3] 初始化完成。最大迭代次数：{self.max_iterations}。")

    def _load_config(self):
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"配置文件未找到：{self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.agents_config = yaml.safe_load(f)

        for name, cfg in self.agents_config.items():
            if cfg.get('is_default', False):
                self.default_agent = name
                break

        if not self.default_agent and self.agents_config:
            self.default_agent = list(self.agents_config.keys())[0]

        logger.debug(f"📄 配置加载完成，默认 Agent: {self.default_agent}")

    def _get_tools_definition(self, tool_names: List[str]) -> str:
        if not tool_names:
            return "无可用工具。请仅通过文本进行分析和规划。"

        tools_schema_list = skill_registry.get_tools_by_names(tool_names)
        if not tools_schema_list:
            return "无可用工具。请仅通过文本进行分析和规划。"

        clean_tools = []
        for tool in tools_schema_list:
            if callable(tool): continue
            if isinstance(tool, dict) and "function" in tool:
                func_info = tool["function"]
                clean_tools.append({
                    "name": func_info.get("name", "unknown"),
                    "description": func_info.get("description", "No description"),
                    "parameters": func_info.get("parameters", {})
                })
            elif isinstance(tool, dict) and "name" in tool:
                clean_tools.append({
                    "name": tool.get("name"),
                    "description": tool.get("description", "No description"),
                    "parameters": tool.get("parameters", {})
                })

        output_lines = ["可用工具列表："]
        for t in clean_tools:
            output_lines.append(f"- **{t['name']}**: {t['description']}")
        return "\n".join(output_lines)

    def _init_contexts(self):
        for name, config in self.agents_config.items():
            agent_session_id = f"{self.session_id}_{name}"
            ctx = ContextManager(
                session_id=agent_session_id,
                save_dir="./sessions",
                max_context_chars=25000
            )

            allowed_tool_names = config.get('tools', [])
            tools_schema_list = skill_registry.get_tools_by_names(allowed_tool_names)
            self.agent_tools_cache[name] = tools_schema_list

            tool_desc_list = []
            if tools_schema_list:
                for t in tools_schema_list:
                    func = t.get('function', {})
                    fname = func.get('name', 'unknown')
                    fdesc = func.get('description', '无描述')
                    params = func.get('parameters', {})
                    props = params.get('properties', {})
                    param_summary = json.dumps({k: v.get('type') for k, v in props.items()}, ensure_ascii=False)
                    tool_desc_list.append(f"- {fname}: {fdesc}\n  参数示例：{param_summary}")
                tool_desc_str = "\n".join(tool_desc_list)
            else:
                tool_desc_str = "无可用工具。请仅通过文本进行分析和规划。"

            raw_prompt = config.get('system_prompt', '你是一个有用的助手。')
            if "{tool_definitions}" in raw_prompt:
                final_prompt = raw_prompt.format(tool_definitions=tool_desc_str)
            else:
                final_prompt = f"{raw_prompt}\n\n【当前可用技能】:\n{tool_desc_str}"

            final_prompt += "\n\n注意：如果你发现任务需要其他领域的专家，或者需要用户确认细节，请在 Thought 中明确指出。不要强行完成不属于你职责的任务。"

            ctx.add_fixed_message(role="system", content=final_prompt)
            self.contexts[name] = ctx
            logger.debug(f"📝 [{name}] 上下文初始化完成")

    def _build_router_prompt_template(self) -> str:
        agent_descriptions = []
        for name, config in self.agents_config.items():
            desc = config.get('description', '无描述')
            keywords = ", ".join(config.get('routing_keywords', []))
            allowed_tools = config.get('tools', [])
            tool_info = f"[技能：{', '.join(allowed_tools)}]" if allowed_tools else "[纯对话]"
            agent_descriptions.append(f"- **{name}**: {desc} {tool_info} (场景：{keywords})")

        agents_list_str = "\n".join(agent_descriptions)
        return f"""你是一个智能意图路由助手。
可用 Agent 列表：
{agents_list_str}

规则：
1. 分析用户输入，选择最合适的**第一个** Agent。
2. 只返回 JSON: {{"target_agent": "name", "reason": "..."}}
"""

    def _build_orchestrator_prompt(self) -> str:
        agent_names = list(self.agents_config.keys())
        return f"""你是一个项目协调员 (Orchestrator)。
当前任务正在执行中。你需要根据【当前状态】和【最新结果】，决定下一步行动。

可选的下一步 Agent: {", ".join(agent_names)}

决策逻辑：
1. 如果任务已完全完成，输出："STATUS: COMPLETE"
2. 如果当前 Agent 需要用户提供更多信息才能继续，输出："STATUS: WAITING_USER"
3. 如果任务未完成，且需要特定专家介入，输出："NEXT_AGENT: <agent_name>"
4. 如果当前 Agent 还可以继续工作，输出："CONTINUE_CURRENT: <agent_name>"

⚠️ 重要规则：
- **严禁**输出 "NEXT_AGENT: user"。如果需要用户输入，必须使用 "STATUS: WAITING_USER"。
- 只输出一行指令。
"""

    async def route_request(self, user_input: str) -> str:
        history_context = ""
        if self.global_history:
            recent_history = self.global_history[-8:]
            history_lines = []
            for msg in recent_history:
                role = msg.get("role", "unknown")
                content = msg.get("content", "")
                preview = content[:100] + "..." if len(content) > 100 else content
                role_cn = "用户" if role == "user" else "AI/系统"
                history_lines.append(f"{role_cn}: {preview}")
            history_context = "\n".join(history_lines)

        context_text = f"【历史对话摘要】:\n{history_context}\n\n【当前最新输入】:\n{user_input}" if history_context else f"用户输入：{user_input}"

        messages = [
            {"role": "system", "content": self._router_prompt_template},
            {"role": "user", "content": context_text}
        ]

        try:
            response = await self.llm.chat(messages=messages, tools=None)
            content = response.get("content", "{}")
            if "{" in content:
                start = content.find("{")
                end = content.rfind("}") + 1
                if end > start:
                    result = json.loads(content[start:end])
                    target = result.get("target_agent")
                    if target and target in self.contexts:
                        return target
            logger.warning("⚠️ 路由解析失败，回退到默认 Agent")
        except Exception as e:
            logger.error(f"❌ 路由过程出错：{e}")

        return self.default_agent

    async def decide_next_step(self, current_agent: str, last_result: str, global_history: List[Dict]) -> Tuple[
        str, bool, str]:
        import re

        # --- 【关键修复】步骤 0: 再次检查 last_result 中是否包含 HANDOVER 协议 ---
        handover_pattern = r"<<HANDOVER:\s*([a-zA-Z0-9_]+)>>"
        match = re.search(handover_pattern, last_result)
        if match:
            target = match.group(1).strip().lower()
            logger.info(f"🚩 [协调器二次检查] 检测到延迟的交接指令：{current_agent} -> {target}")
            if target == "user":
                return current_agent, True, 'WAITING_USER'
            if target in self.contexts:
                return target, False, 'SWITCH'
            else:
                logger.warning(f"⚠️ 交接目标 '{target}' 未在配置中找到")

        # --- 特殊处理：检测错误状态 ---
        if "达到最大尝试次数" in last_result or "陷入循环" in last_result or "系统错误" in last_result:
            logger.warning("⚠️ 检测到 Agent 执行异常，强制转入等待用户状态以避免死循环。")
            return current_agent, True, 'WAITING_USER'

        # --- 步骤 2: 通用 LLM 决策 ---
        agent_names = list(self.agents_config.keys())
        result_summary = last_result[-1000:] if len(last_result) > 1000 else last_result

        generic_prompt = f"""你是一个通用的多智能体协作协调员。
    当前执行者：{current_agent}
    可用协作者列表：{', '.join(agent_names)}

    当前执行者的最新输出摘要：
    ---
    {result_summary}
    ---

    请判断下一步行动：
    1. 任务完成 -> "STATUS: COMPLETE"
    2. 需要用户输入 -> "STATUS: WAITING_USER"
    3. 需要切换专家 -> "NEXT_AGENT: <agent_name>"
    4. 继续当前 -> "CONTINUE_CURRENT: {current_agent}"

    ⚠️ 只输出一行指令。
    """

        messages = [
            {"role": "system", "content": generic_prompt},
            {"role": "user", "content": "请分析并决定下一步。"}
        ]

        try:
            response = await self.llm.chat(messages=messages, tools=None)
            text = response.get("content", "").strip()
            text_upper = text.upper()

            logger.debug(f"🤖 LLM 决策原始输出：{text}")

            if "STATUS: COMPLETE" in text_upper or text_upper == "COMPLETE":
                return current_agent, True, 'COMPLETE'

            if "STATUS: WAITING_USER" in text_upper or text_upper == "WAITING_USER" or "WAITING_USER" in text_upper:
                return current_agent, True, 'WAITING_USER'

            match_next = re.search(r"NEXT_AGENT:\s*([a-zA-Z0-9_]+)", text, re.IGNORECASE)
            if match_next:
                next_name = match_next.group(1).strip().lower()
                if next_name in self.contexts:
                    return next_name, False, 'SWITCH'

            return current_agent, False, 'CONTINUE'

        except Exception as e:
            logger.error(f"💥 LLM 决策过程出错：{e}")
            return current_agent, True, 'ERROR_FALLBACK'

    async def run(self, user_input: str) -> str:
        logger.info(f"🚀 启动多智能体协作任务：{user_input[:50]}...")

        current_agent_name = await self.route_request(user_input)
        logger.info(f"🎯 初始指派：{current_agent_name}")

        self.global_history.append({"role": "user", "content": user_input})

        switch_count = 0
        final_response = ""
        status_type = 'CONTINUE'

        while switch_count < self.max_agent_switches:
            if current_agent_name not in self.contexts:
                return "❌ 错误：目标 Agent 不存在。"

            ctx = self.contexts[current_agent_name]

            if switch_count > 0:
                summary_lines = []
                for h in self.global_history[-2:]:
                    role = h.get('role')
                    content = h.get('content', '')
                    if isinstance(content, str) and len(content) > 200:
                        content = content[:200] + "...(truncated)"
                    summary_lines.append(f"[{role}]: {content}")
                history_snippet = "\n".join(summary_lines)
                handover_msg = f"\n[System Handover] 任务已从其他 Agent 转交给你。之前的进展如下：\n{history_snippet}\n请基于此继续工作。"
                ctx.add_user_message(handover_msg)
            elif switch_count == 0:
                ctx.add_user_message(user_input)

            agent_result = await self._run_react_loop(current_agent_name, is_initial=(switch_count == 0))

            # 【关键修复】如果结果是系统级错误，不要将其作为正常的 assistant 消息加入全局历史
            # 而是作为一条系统警告加入，或者直接终止
            if agent_result.startswith("系统错误："):
                logger.error(f"💥 [{current_agent_name}] 发生严重错误，终止工作流。")
                final_response = f"任务在 [{current_agent_name}] 阶段遭遇系统错误而中断：{agent_result}"
                break

            self.global_history.append({"role": "assistant", "content": f"[{current_agent_name}]: {agent_result}"})

            next_agent, is_complete, status_type = await self.decide_next_step(current_agent_name, agent_result,
                                                                               self.global_history)

            if status_type == 'WAITING_USER':
                logger.info("⏸️ 工作流暂停：等待用户输入")
                final_response = f"{agent_result}\n\n💡 **系统提示**: 智能体需要您提供更多信息才能继续。请回复上述问题，我将自动唤醒相关专家继续工作。"
                break

            if status_type == 'COMPLETE':
                final_response = agent_result
                logger.info("✅ 任务全部完成。")
                break

            if status_type == 'SWITCH':
                if next_agent != current_agent_name:
                    switch_count += 1
                    current_agent_name = next_agent
                    logger.info(f"🔄 发生切换，剩余切换次数：{self.max_agent_switches - switch_count}")
                    continue

            if status_type == 'CONTINUE':
                logger.warning(f"⚠️ 状态为 CONTINUE 但未在内部循环解决，防止死循环，强制结束。")
                final_response = agent_result + "\n[系统：当前智能体似乎陷入循环，已强制停止。]"
                break

        if not final_response and status_type != 'WAITING_USER':
            final_response = "任务已达到最大协作轮次，未能完全完成。"

        return final_response

    async def _run_react_loop(self, agent_name: str, is_initial: bool = False) -> str:
        ctx = self.contexts[agent_name]
        iteration = 0
        final_answer = ""
        last_observation = None
        tools_executed_count = 0
        consecutive_plans = 0

        current_tools_def = self.agent_tools_cache.get(agent_name, [])
        available_tool_names = []
        if current_tools_def:
            for t in current_tools_def:
                if isinstance(t, dict) and "function" in t:
                    available_tool_names.append(t["function"].get("name", "unknown"))
                elif isinstance(t, dict) and "name" in t:
                    available_tool_names.append(t["name"])

        tool_names_str = "、".join(available_tool_names) if available_tool_names else "可用工具"

        while iteration < self.max_iterations:
            iteration += 1
            logger.info(f"🔄 [{agent_name}] 第 {iteration} 轮思考...")

            raw_messages = ctx.get_full_messages()
            clean_messages, last_observation = self._clean_and_inject_observation(raw_messages, last_observation)

            try:
                llm_response = await self.llm.chat(
                    messages=clean_messages,
                    tools=current_tools_def if current_tools_def else None
                )

                content = llm_response.get("content", "")
                tool_calls = llm_response.get("tool_calls", [])
                response_text = content or ""

                # ✅ 情况 A: 检测到原生 Tool Calls
                if tool_calls:
                    logger.info(f"🛠️ [{agent_name}] 检测到 {len(tool_calls)} 个原生工具调用")
                    tools_executed_count += len(tool_calls)
                    consecutive_plans = 0

                    if "Thought" not in response_text:
                        response_text = f"Thought: 我需要调用工具来完成此步骤。\n" + response_text

                    clean_tc_for_storage = []
                    for t in tool_calls:
                        if isinstance(t, dict):
                            clean_tc_for_storage.append(t)
                        elif hasattr(t, 'model_dump'):
                            clean_tc_for_storage.append(t.model_dump())
                        elif hasattr(t, 'dict'):
                            clean_tc_for_storage.append(t.dict())
                        else:
                            clean_tc_for_storage.append({
                                "id": getattr(t, 'id', ''), "type": "function",
                                "function": {"name": getattr(getattr(t, 'function', None), 'name', ''),
                                             "arguments": getattr(getattr(t, 'function', None), 'arguments', '')}
                            })

                    # 只有成功的响应才存入上下文
                    ctx.add_assistant_message(content=response_text, tool_calls=clean_tc_for_storage)

                    observations = []
                    for idx, tc in enumerate(tool_calls):
                        if isinstance(tc, dict):
                            tid = tc.get('id', f"call_{iteration}_{idx}")
                            action = tc.get('function', {}).get('name', 'unknown')
                            args_str = tc.get('function', {}).get('arguments', '{}')
                        else:
                            tid = getattr(tc, 'id', f"call_{iteration}_{idx}")
                            action = getattr(getattr(tc, 'function', None), 'name', 'unknown')
                            args_str = getattr(getattr(tc, 'function', None), 'arguments', '{}')

                        logger.info(f"   ➡️ 执行工具 #{idx + 1}: {action}")
                        try:
                            observation = await self._invoke_tool(action, args_str)
                            obs_str = str(observation)
                            logger.info(f"   👁️ 观察结果：{obs_str[:150]}...")
                            observations.append(obs_str)
                            ctx.add_tool_message(content=obs_str, tool_call_id=tid)
                        except Exception as e:
                            # 工具执行错误：格式化错误信息并作为 Observation 返回给 LLM，但不中断循环
                            error_msg = f"工具执行失败：{str(e)}"
                            logger.error(f"   ❌ 工具执行错误：{e}")
                            observations.append(error_msg)
                            ctx.add_tool_message(content=error_msg, tool_call_id=tid)

                    last_observation = "\n\n".join(observations)
                    continue

                # ✅ 情况 B: 没有 Tool Calls -> 解析文本
                else:
                    logger.debug(f"📝 [{agent_name}] 无原生工具调用，尝试解析文本...")

                    # 【关键修复 1】优先检测 HANDOVER 协议
                    handover_match = re.search(r"<<HANDOVER:\s*([a-zA-Z0-9_]+)>>", response_text)
                    if handover_match:
                        logger.info(f"🚩 [{agent_name}] 检测到交接协议，视为任务完成。")
                        final_answer = response_text
                        ctx.add_assistant_message(content=response_text)
                        break

                    thought, action, action_input, is_final, answer = self._parse_react_response(response_text)

                    if thought:
                        logger.info(f"💭 思考：{thought.strip()}")

                    if is_final and answer:
                        final_answer = answer
                        ctx.add_assistant_message(content=answer)
                        logger.info(f"✅ [{agent_name}] 达成最终答案")
                        break

                    if action:
                        logger.info(f"🛠️ 执行动作 (文本解析): {action}")
                        ctx.add_assistant_message(content=response_text)
                        try:
                            observation = await self._invoke_tool(action, action_input)
                            obs_str = str(observation)
                            logger.info(f"👁️ 观察结果：{obs_str[:200]}...")
                            tid = f"call_text_{iteration}"
                            ctx.add_tool_message(content=obs_str, tool_call_id=tid)
                            last_observation = obs_str
                            consecutive_plans = 0
                            continue
                        except Exception as e:
                            error_msg = f"工具执行失败：{str(e)}"
                            ctx.add_tool_message(content=error_msg, tool_call_id=tid)
                            last_observation = error_msg
                            continue

                    # 3. 既无工具调用，也无 Final Answer，也无 HANDOVER -> 检测是否为“只说不做”
                    else:
                        plan_keywords = ["我将", "接下来", "计划", "步骤", "首先", "然后", "准备", "打算", "分析",
                                         "检查"]
                        is_planning = any(k in response_text for k in plan_keywords)

                        if is_planning and len(response_text.strip()) > 20:
                            consecutive_plans += 1
                            logger.warning(
                                f"⚠️ [{agent_name}] 检测到'只说不做' (Plan only)。连续次数：{consecutive_plans}")
                            ctx.add_assistant_message(content=response_text)

                            if consecutive_plans >= 2:
                                logger.critical(
                                    f"🚨 [{agent_name}] 连续 {consecutive_plans} 次只输出计划！强制注入强指令。")
                                last_observation = (
                                    f"🚨 严重警告：你已经连续两次只输出计划而没有调用任何工具或发出交接指令！\n"
                                    f"系统现在要求你：**立即停止解释和规划**。\n"
                                    f"请直接调用你可用列表中的工具（如：{tool_names_str}）来执行具体的操作，或者如果任务已完成，请使用 <<HANDOVER: ...>> 进行交接。\n"
                                    f"不要再生成任何文本计划，直接行动！"
                                )
                                consecutive_plans = 0
                            else:
                                last_observation = (
                                    "⚠️ 系统提示：你列出了详细的计划，但尚未执行任何实际操作。\n"
                                    "请不要只输出文本计划，必须立即调用可用工具来执行你计划中的第一步，或者如果任务已完成请使用 <<HANDOVER>>。\n"
                                    "现在请调用工具或进行交接。"
                                )
                            continue

                        elif content and len(content.strip()) > 10 and not is_planning:
                            logger.info("⚠️ 检测到隐式回答 (非计划类)，视为最终答案。")
                            final_answer = content
                            ctx.add_assistant_message(content=content)
                            break

                        else:
                            logger.warning(f"⚠️ [{agent_name}] 第 {iteration} 轮未产生有效行动或答案。")
                            if tools_executed_count > 0 and iteration > 5:
                                logger.info("💡 检测到工具已执行完毕，LLM 无后续动作，尝试自动总结退出。")
                                final_answer = f"任务执行完毕。最后的状态是：{last_observation}" if last_observation else "任务执行完毕。"
                                ctx.add_assistant_message(content=final_answer)
                                break

                            if iteration > self.max_iterations - 2:
                                final_answer = "智能体未能生成有效的行动计划。"
                                break
                            continue

            except Exception as e:
                # 【关键修复 2】LLM 调用本身失败（网络错误、API 限额等）
                # 绝对不要将错误信息写入 ctx，这会污染上下文
                logger.error(f"💥 [{agent_name}] LLM 调用失败：{e}", exc_info=True)
                # 直接返回一个干净的错误字符串，由上层 run() 方法处理
                return f"系统错误：无法连接到智能大脑 ({str(e)})"

        if not final_answer:
            if iteration >= self.max_iterations:
                logger.warning(f"⚠️ [{agent_name}] 达到最大迭代次数 ({self.max_iterations})，强制停止。")
                if tools_executed_count > 0 and last_observation:
                    final_answer = f"任务部分完成。已执行 {tools_executed_count} 个工具。最后结果：{last_observation}"
                else:
                    final_answer = "智能体已达到最大尝试次数，未能得出最终结论。请检查是否需要更多步骤或切换专家。"
            else:
                final_answer = "智能体执行过程中断。"
            ctx.add_assistant_message(content=final_answer)

        return final_answer

    def _clean_and_inject_observation(self, messages: List[Dict], pending_observation: Optional[str]) -> Tuple[
        List[Dict], Optional[str]]:
        cleaned = []
        seen_system = False

        for msg in messages:
            if not isinstance(msg, dict):
                logger.warning(f"⚠️ 跳过非字典消息：{type(msg)}")
                continue

            role = msg.get("role")

            if role == "system":
                if not seen_system:
                    content = msg.get("content", "")
                    if not isinstance(content, str): content = str(content)
                    cleaned.append({"role": "system", "content": content})
                    seen_system = True
                continue

            if role == "assistant":
                content = msg.get("content", "")
                tool_calls = msg.get("tool_calls")

                if tool_calls:
                    continue

                if content:
                    if not isinstance(content, str): content = str(content)
                    # 【防御性编程】过滤掉可能意外混入的纯错误标记
                    if content.strip() == "Error:" or content.strip() == "系统错误：":
                        continue
                    cleaned.append({"role": "assistant", "content": content})
                continue

            if role == "tool":
                continue

            if role == "user":
                content = msg.get("content", "")
                if not isinstance(content, str): content = str(content)
                cleaned.append({"role": "user", "content": content})

        if pending_observation is not None:
            obs_str = str(pending_observation)
            obs_msg = f"Observation: {obs_str}"
            cleaned.append({"role": "user", "content": obs_msg})
            return cleaned, None

        return cleaned, pending_observation

    def _parse_react_response(self, text: str) -> Tuple[
        Optional[str], Optional[str], Optional[str], bool, Optional[str]]:
        thought_match = re.search(REACT_PATTERNS["thought"], text, re.DOTALL)
        action_match = re.search(REACT_PATTERNS["action"], text)
        input_match = re.search(REACT_PATTERNS["action_input"], text, re.DOTALL)
        final_match = re.search(REACT_PATTERNS["final_answer"], text, re.DOTALL)

        thought = thought_match.group(1).strip() if thought_match else None

        action = None
        if action_match:
            raw_action = action_match.group(1).strip()
            if raw_action.startswith("Function."):
                action = raw_action.split(".", 1)[1]
            else:
                action = raw_action

        action_input = None
        if input_match:
            raw_input = input_match.group(
                1).strip() if input_match.lastindex and input_match.lastindex >= 1 else input_match.group(0)
            raw_input = re.sub(r"^```(?:json)?\s*", "", raw_input)
            raw_input = re.sub(r"\s*```$", "", raw_input)
            action_input = raw_input

        is_final = False
        answer = None
        if final_match:
            is_final = True
            answer = final_match.group(1).strip()

        return thought, action, action_input, is_final, answer

    async def _invoke_tool(self, name: str, args_str: str):
        clean_name = name.replace("Function.", "").strip()
        handler = skill_registry.get_handler(clean_name)

        if handler is None:
            schema = skill_registry.find_tool_fuzzy(clean_name)
            if schema:
                real_name = schema['function']['name']
                handler = skill_registry.get_handler(real_name)
                logger.info(f"🔍 模糊匹配找到工具：{clean_name} -> {real_name}")

        if handler is None:
            raise Exception(f"Tool '{clean_name}' not found in registry")

        try:
            args_dict = json.loads(args_str)
        except json.JSONDecodeError:
            try:
                args_dict = json.loads(args_str.replace("'", '"'))
            except Exception:
                raise ValueError(f"Invalid JSON arguments: {args_str}")

        logger.debug(f"🚀 调用工具 {clean_name} 参数：{args_dict}")
        return await handler(args_dict)

    def clear_agent_history(self, agent_name: str):
        if agent_name in self.contexts:
            self.contexts[agent_name].clear_history()
            logger.info(f"🧹 已清除 [{agent_name}] 的历史记忆")