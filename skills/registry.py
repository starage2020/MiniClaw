import os
import json
import logging
import importlib.util
import sys
import inspect

logger = logging.getLogger("miniClaw.Registry")


class SkillRegistry:
    def __init__(self):
        # self.skills: 存储完整信息 {name: {meta, execute, wrapped_execute}}
        # 这是一个字典，Key 是工具名，Value 是包含元数据和函数的对象
        self.skills = {}

        # self.handlers: 仅存储可直接调用的异步函数 {name: wrapped_execute}
        self.handlers = {}

    def load_all(self):
        """扫描并加载所有技能"""
        logger.info("🔍 正在扫描技能目录...")

        # 获取当前文件所在的绝对路径 (skills/registry.py 的目录)
        current_dir = os.path.dirname(os.path.abspath(__file__))

        # 确保项目根目录在 sys.path 中，以便 import skills.internal_skills.xxx 能成功
        project_root = os.path.dirname(current_dir)
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
            logger.debug(f"已将项目根目录加入 sys.path: {project_root}")

        loaded_count = 0
        for skill_type in ['internal_skills', 'external_skills']:
            type_dir = os.path.join(current_dir, skill_type)

            if not os.path.exists(type_dir):
                logger.warning(f"⚠️ 目录不存在，跳过: {type_dir}")
                continue

            for skill_name in os.listdir(type_dir):
                skill_path = os.path.join(type_dir, skill_name)

                if os.path.isdir(skill_path):
                    meta_json_path = os.path.join(skill_path, 'meta.json')
                    if os.path.exists(meta_json_path):
                        try:
                            self._load_skill(skill_name, meta_json_path, skill_type)
                            loaded_count += 1
                        except Exception as e:
                            logger.error(f"❌ 加载技能 {skill_name} 时发生未捕获错误: {e}", exc_info=True)
                    else:
                        logger.debug(f"跳过 (无 meta.json): {skill_name}")

        logger.info(f"🎉 技能加载完成！共加载 {len(self.skills)} 个工具。")
        logger.info(f"🛠️ 可用工具列表: {list(self.skills.keys())}")

    def _load_skill(self, name, path, skill_type):
        """加载单个技能并自动包装参数解析逻辑"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                meta = json.load(f)

            # 动态导入模块
            module_path = f"skills.{skill_type}.{name}"

            # 尝试导入
            try:
                spec = importlib.util.find_spec(module_path)
                if spec is None:
                    raise ImportError(f"找不到模块 spec: {module_path}")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            except ImportError as e:
                logger.error(f"标准导入失败 ({e})，请检查 {name} 目录下是否有 __init__.py 或文件名是否匹配。")
                raise e

            # 检查是否有 execute 函数
            if not hasattr(module, 'execute'):
                raise AttributeError(f"模块 {name} 中缺少 execute 函数")

            original_execute = module.execute

            # 🔍 【核心修复】检测原始函数签名，决定调用策略
            sig = inspect.signature(original_execute)
            params_count = len(sig.parameters)
            # 检查是否有 **kwargs
            has_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())

            # 策略：
            # 1. 如果只有 1 个参数 且 没有 **kwargs -> 认为该函数期望接收一个完整的字典/对象 (execute(params))
            # 2. 否则 -> 认为该函数期望接收解包的关键字参数 (execute(**kwargs) 或 execute(a, b))
            use_direct_pass = (params_count == 1 and not has_kwargs)

            logger.debug(
                f"[{name}] 函数签名分析: 参数数={params_count}, 有Kwargs={has_kwargs}, 策略={'直接传参' if use_direct_pass else '解包传参'}")

            # ✅ 创建参数解析包装器
            async def wrapped_execute(input_args):
                import json as json_lib
                try:
                    # 1. 标准化输入为字典
                    if isinstance(input_args, str):
                        args_dict = json_lib.loads(input_args)
                    elif isinstance(input_args, dict):
                        args_dict = input_args
                    else:
                        raise TypeError(f"不支持的参数类型: {type(input_args)}")

                    logger.debug(f"[{name}] 解析后的参数字典: {args_dict}")

                    # 2. 根据策略调用原始函数
                    if use_direct_pass:
                        # 策略 A: 直接传入整个字典 (适配 async def execute(params):)
                        return await original_execute(args_dict)
                    else:
                        # 策略 B: 解包字典 (适配 async def execute(**kwargs): 或 async def execute(a, b):)
                        return await original_execute(**args_dict)

                except json_lib.JSONDecodeError as e:
                    logger.error(f"[{name}] JSON 解析失败: {e}")
                    raise ValueError(f"工具参数格式错误 (非法 JSON): {e}")
                except TypeError as e:
                    logger.error(f"[{name}] 参数匹配失败 (TypeError): {e}. 传入参数: {args_dict}")
                    # 提供更友好的错误提示
                    if "unexpected keyword argument" in str(e):
                        raise TypeError(f"工具 {name} 参数名称不匹配: {e}")
                    elif "missing a required argument" in str(e):
                        raise TypeError(f"工具 {name} 缺少必要参数: {e}")
                    else:
                        raise TypeError(f"工具 {name} 调用错误: {e}")
                except Exception as e:
                    logger.error(f"[{name}] 执行出错: {e}", exc_info=True)
                    raise e

            # 注册
            self.skills[name] = {
                "meta": meta,
                "execute": original_execute,  # 保留原始函数引用
                "wrapped_execute": wrapped_execute,  # 存储包装后的函数
                "strategy": "direct" if use_direct_pass else "unpack"  # 记录策略用于调试
            }

            # handlers 存储包装后的函数，供 Runner 直接调用
            self.handlers[name] = wrapped_execute

            logger.info(f"✅ 已加载技能: {name} (策略: {'直接传参' if use_direct_pass else '解包传参'})")

        except Exception as e:
            logger.error(f"❌ 加载技能失败 {name}: {e}", exc_info=True)
            raise e

    def get_tools_definition(self):
        """获取所有工具定义列表 (用于发送给 LLM)"""
        tools = []
        for name, skill_data in self.skills.items():
            meta = skill_data['meta']
            func_def = meta.get('function', {})
            tool_def = {
                "type": "function",
                "function": {
                    "name": func_def.get('name', name),
                    "description": func_def.get('description', ''),
                    "parameters": func_def.get('parameters', {})
                }
            }
            tools.append(tool_def)
        return tools

    def get_tools_by_names(self, names: list):
        """根据名称列表获取工具定义 (用于特定 Agent)"""
        tools = []
        for name in names:
            if name in self.skills:
                meta = self.skills[name]['meta']
                func_def = meta.get('function', {})
                tool_def = {
                    "type": "function",
                    "function": {
                        "name": func_def.get('name', name),
                        "description": func_def.get('description', ''),
                        "parameters": func_def.get('parameters', {})
                    }
                }
                tools.append(tool_def)
            else:
                logger.warning(f"⚠️ 请求的工具 {name} 未找到")
        return tools

    def get_handler(self, name):
        """严格匹配获取包装后的处理器 (用于执行)"""
        handler = self.handlers.get(name)
        if handler:
            logger.debug(f"🔑 获取到处理器: {name}")
        else:
            logger.debug(f"⚠️ 未找到处理器: {name}")
        return handler

    def find_tool_fuzzy(self, requested_name: str):
        """
        智能模糊查找，返回工具的 Schema 定义 (字典)。
        注意：不再返回 wrapped_execute 函数，因为 LLM 只需要看定义。
        """
        target = requested_name.lower().strip()

        # 1. 优先精确匹配 (直接返回 Schema)
        if requested_name in self.skills:
            meta = self.skills[requested_name]['meta']
            func_def = meta.get('function', {})
            return {
                "type": "function",
                "function": {
                    "name": func_def.get('name', requested_name),
                    "description": func_def.get('description', ''),
                    "parameters": func_def.get('parameters', {})
                }
            }

        # 2. 模糊匹配
        for name, data in self.skills.items():
            meta_func = data['meta'].get('function', {})
            meta_desc = meta_func.get('description', '').lower()
            meta_name = meta_func.get('name', name).lower()

            # 匹配名称 或 描述
            if target in meta_name or target in meta_desc:
                logger.debug(f"🔍 模糊匹配成功: '{requested_name}' -> '{name}'")
                # 返回格式化后的 Schema
                return {
                    "type": "function",
                    "function": {
                        "name": meta_func.get('name', name),
                        "description": meta_func.get('description', ''),
                        "parameters": meta_func.get('parameters', {})
                    }
                }

        logger.debug(f"❌ 未找到任何匹配的工具: '{requested_name}'")
        return None

    @property
    def tools(self):
        """
        返回所有已注册技能的字典 {name: {meta, execute, wrapped_execute}}。
        这样 runner.py 中的 'if name in skill_registry.tools' 才能正常工作。
        """
        return self.skills  # 直接返回内部字典，不要转成 list


# 全局单例实例
skill_registry = SkillRegistry()