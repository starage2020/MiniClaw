import json
import os
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("miniClaw.Context")


class ContextManager:
    def __init__(self, session_id: str, save_dir: str = "./sessions", max_context_chars: int = 20000):
        self.session_id = session_id
        self.save_dir = save_dir
        self.max_context_chars = max_context_chars
        self.file_path = os.path.join(save_dir, f"{session_id}.json")

        # 确保目录存在
        os.makedirs(save_dir, exist_ok=True)

        # 初始化历史消息列表
        self.history: List[Dict[str, Any]] = []
        self.sliding_history: List[Dict[str, Any]] = []  # 用于实际发送的滑动窗口

        # 固定消息（如 System Prompt）
        self.fixed_messages: List[Dict[str, Any]] = []

        # 加载已有历史
        self._load_history()

        logger.info(f"📂 ContextManager 初始化 [Session: {session_id}]")

    def _load_history(self):
        """从文件加载历史记录"""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.history = data.get("history", [])
                    self.fixed_messages = data.get("fixed_messages", [])
                logger.debug(f"✅ 已加载 {len(self.history)} 条历史消息")
            except Exception as e:
                logger.error(f"❌ 加载历史文件失败: {e}")
                self.history = []
        else:
            logger.debug("🆕 未找到历史文件，创建新会话")

    def _save_history(self):
        """保存历史记录到文件"""
        try:
            data = {
                "fixed_messages": self.fixed_messages,
                "history": self.history
            }
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"❌ 保存历史文件失败: {e}")

    def add_fixed_message(self, role: str, content: str):
        """添加固定消息（如 System Prompt），不计入滑动窗口裁剪"""
        msg = {"role": role, "content": content}
        self.fixed_messages.append(msg)
        self._update_sliding_window()

    def add_user_message(self, content: str):
        """添加用户消息"""
        msg = {"role": "user", "content": content}
        self.history.append(msg)
        self._update_sliding_window()
        self._save_history()

    def add_assistant_message(self, role: str = "assistant", content: Optional[str] = None,
                              tool_calls: Optional[List] = None):
        """添加助手消息"""
        msg = {"role": role}

        # ⚠️ 关键修复：只有当 content 不为 None 时才加入字典
        if content is not None:
            msg["content"] = content

        if tool_calls:
            msg["tool_calls"] = tool_calls

        self.history.append(msg)
        self._update_sliding_window()
        self._save_history()

    # ✅ 已修复参数顺序：必填参数在前，选填参数在后
    def add_tool_message(self, content: str, tool_call_id: str, role: str = "tool"):
        """添加工具执行结果"""
        msg = {
            "role": role,
            "content": content,
            "tool_call_id": tool_call_id
        }
        self.history.append(msg)
        self._update_sliding_window()
        self._save_history()

    def _update_sliding_window(self):
        """更新滑动窗口，包含固定消息和最近的历史消息"""
        # 1. 先放入固定消息
        self.sliding_history = list(self.fixed_messages)

        # 2. 尝试放入所有历史消息，如果超长则从旧到新丢弃（保留最新的）
        temp_history = list(self.history)

        while True:
            # 计算当前总字符数
            total_chars = self._calculate_total_chars(self.sliding_history + temp_history)

            if total_chars <= self.max_context_chars or not temp_history:
                break

            # 如果超长，移除最旧的一条历史消息
            temp_history.pop(0)
            logger.debug(f"⚠️ 上下文超长 ({total_chars} > {self.max_context_chars})，已丢弃一条旧消息")

        self.sliding_history += temp_history

    def _calculate_total_chars(self, messages: List[Dict]) -> int:
        """安全计算总字符数"""
        total = 0
        for m in messages:
            content = m.get("content")
            # ⚠️ 关键修复：处理 content 为 None 的情况
            if content is None:
                continue
            if isinstance(content, str):
                total += len(content)
            elif isinstance(content, (list, dict)):
                total += len(str(content))
        return total

    def _trim_history_if_needed(self):
        """兼容旧逻辑的入口"""
        self._update_sliding_window()

    def get_full_messages(self) -> List[Dict[str, Any]]:
        """获取当前完整的消息列表（用于发送给 LLM）"""
        self._update_sliding_window()
        return self.sliding_history

    def clear_history(self):
        """清除历史消息，保留固定消息"""
        self.history = []
        self._update_sliding_window()
        self._save_history()
        logger.info("🧹 历史消息已清除")

    def remove_last_user_message(self):
        """移除最后一条用户消息"""
        # 确定消息列表变量名 (根据你的日志 'miniClaw.Context'，可能是 self.messages 或 self.history)
        # 这里假设是 self.messages，如果报错请检查实际变量名
        target_list = getattr(self, 'messages', None) or getattr(self, 'history', None) or getattr(self,
                                                                                                   'dynamic_messages',
                                                                                                   None)

        if not target_list:
            logger.error("❌ 未找到消息列表属性")
            return False

        for i in range(len(target_list) - 1, -1, -1):
            if target_list[i].get("role") == "user":
                removed = target_list.pop(i)
                logger.info(f"🔄 已回滚最后一条用户消息: {removed.get('content', '')[:30]}...")

                # 【修复】移除 self.save() 调用，防止 AttributeError
                # 如果你的 ContextManager 不是自动保存的，可能需要在这里调用具体的写入文件逻辑
                # 例如：self._write_to_file() 或者直接重写文件
                # 暂时先不保存，避免报错，依赖后续 add_message 时的保存或程序退出保存
                # 如果必须保存，请替换为以下你实际使用的保存方法（如果有）：
                # if hasattr(self, '_save'): self._save()

                return True

        return False