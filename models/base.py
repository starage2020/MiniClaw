from abc import ABC, abstractmethod
from typing import List, Dict

class BaseLLM(ABC):
    @abstractmethod
    async def chat(self, messages: List[Dict], tools: List[Dict]) -> Dict:
        """
        调用大模型
        :param messages: 消息历史列表
        :param tools: 工具定义列表
        :return: 包含 content 或 tool_calls 的字典
        """
        pass