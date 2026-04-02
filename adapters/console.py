import asyncio
from .base import BaseAdapter

class ConsoleAdapter(BaseAdapter):
    """本地终端适配器"""

    def __init__(self):
        super().__init__("Console")
        self.prompt_text = "\n👤 我: "

    async def get_input(self) -> str:
        """异步读取命令行输入"""
        try:
            # 使用 asyncio.to_thread 避免阻塞事件循环
            return await asyncio.to_thread(input, self.prompt_text)
        except EOFError:
            return "/exit"
        except KeyboardInterrupt:
            return "/exit"

    def print(self, message: str):
        """终端打印"""
        print(message)