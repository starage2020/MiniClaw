import os
import json
import logging
from typing import List, Dict
from config.settings import settings

logger = logging.getLogger("miniClaw.Memory")


class MemoryManager:
    def __init__(self):
        self.file_path = settings.MEMORY_FILE_PATH
        # 确保目录存在
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)

    def save(self, session_id: str, role: str, content: str):
        """追加写入 JSONL"""
        record = {
            "session_id": session_id,
            "role": role,
            "content": content
        }
        with open(self.file_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def load(self, session_id: str, last_n: int = 10) -> List[Dict]:
        """读取最后 N 条上下文"""
        if not os.path.exists(self.file_path):
            return []

        messages = []
        with open(self.file_path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line.strip())
                    if record.get("session_id") == session_id:
                        # 转换为 OpenAI 格式的消息
                        messages.append({
                            "role": record["role"],
                            "content": record["content"]
                        })
                except json.JSONDecodeError:
                    continue

        # 返回最后 N 条
        return messages[-last_n:]