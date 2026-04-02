import asyncio
import logging
from typing import Dict
from adapters.base import StandardMessage

logger = logging.getLogger("miniClaw.Gateway")


class Gateway:
    def __init__(self):
        # 核心设计：基于通道的命令队列
        # Key: session_id, Value: asyncio.Queue
        self.session_queues: Dict[str, asyncio.Queue] = {}
        self.adapters: Dict[str, object] = {}

    def register_adapter(self, name: str, adapter):
        self.adapters[name] = adapter
        logger.info(f"注册适配器: {name}")

    async def dispatch(self, message: StandardMessage):
        """
        接收消息并分发到对应会话的队列
        """
        session_id = message.session_id

        # 获取或创建该会话的专属队列
        if session_id not in self.session_queues:
            self.session_queues[session_id] = asyncio.Queue()
            # 启动该会话的后台消费者
            asyncio.create_task(self._consume_session_queue(session_id))

        # 将消息放入队列
        await self.session_queues[session_id].put(message)
        logger.debug(f"消息已入队: {session_id}")

    async def _consume_session_queue(self, session_id: str):
        """
        串行消费队列 - 保证同一会话的操作有序
        """
        queue = self.session_queues[session_id]
        while True:
            try:
                # 阻塞等待消息
                message = await queue.get()

                # 获取处理该消息的适配器（用于回复）
                # 这里简单处理，实际可能需要从 message 中获取来源
                adapter = self.adapters.get("console")

                # 调用运行器处理核心逻辑
                # 注意：这里传入 adapter 是为了让 runner 能回调发送消息
                await adapter.process_message(message)

                queue.task_done()
            except Exception as e:
                logger.error(f"会话队列消费错误: {e}", exc_info=True)