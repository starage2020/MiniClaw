import logging
from abc import ABC, abstractmethod
from typing import Optional

logger = logging.getLogger("miniClaw.Adapter")

class BaseAdapter(ABC):
    """
    通道基类
    所有通道（控制台、飞书、微信）都必须继承此类并实现核心方法。
    """

    def __init__(self, name: str):
        self.name = name
        logger.info(f"🔌 初始化通道: {self.name}")

    @abstractmethod
    async def get_input(self) -> str:
        """
        异步获取用户输入
        如果是阻塞式的（如控制台），需要包装成异步；
        如果是事件驱动的（如飞书），需要等待队列消息。
        """
        pass

    @abstractmethod
    def print(self, message: str):
        """发送消息给用户"""
        pass

    def print_welcome(self):
        """打印/发送欢迎语"""
        self.print(f"\n{'='*30}\n🤖 {self.name} 系统就绪\n{'='*30}")

    def handle_command(self, command: str, engine) -> Optional[bool]:
        """
        处理系统级命令
        Returns:
            False: 退出程序
            True: 命令已处理，跳过AI逻辑
            None: 非系统命令，交给AI处理
        """
        txt_stripped = command.strip().lower()

        if txt_stripped in ['exit', 'quit', 'q', '关闭']:
            self.print("👋 正在关闭连接...")
            return False

        if txt_stripped == '/clear':
            for agent_name in engine.contexts.keys():
                engine.clear_agent_history(agent_name)
            self.print("🧹 所有智能体历史已清除。")
            return True

        return None