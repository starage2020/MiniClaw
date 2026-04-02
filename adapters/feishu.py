import asyncio
import logging
from typing import Optional
from fastapi import FastAPI, Request
import uvicorn

# --- 修正导入部分 ---
# 尝试直接导入核心类。如果 PyCharm 依然报错，请忽略它，只要运行不报错即可
# 或者尝试从子模块导入: from lark_oapi.api.core import Client
from lark_oapi import Client

logger = logging.getLogger("miniClaw.Feishu")


class FeishuAdapter:
    """飞书机器人适配器 - 修正版"""

    def __init__(self, app_id: str, app_secret: str, port: int = 8080):
        self.name = "Feishu"
        self.app_id = app_id
        self.app_secret = app_secret
        self.port = port

        # 消息队列：用于在 FastAPI 线程和 Asyncio 主循环之间传递消息
        self.message_queue = asyncio.Queue()

        # --- 修正客户端初始化 ---
        # 不再使用 ClientOptions，直接使用 builder 模式或字典
        try:
            # 方式 A: 使用 builder 模式 (推荐)
            self.client = Client.builder() \
                .app_id(app_id) \
                .app_secret(app_secret) \
                .log_level(logging.DEBUG) \
                .build()

            # 方式 B: 如果 builder 报错，尝试直接传字典 (备选)
            # self.client = Client({"app_id": app_id, "app_secret": app_secret})

            logger.info("✅ 飞书客户端初始化成功")
        except Exception as e:
            logger.error(f"❌ 飞书客户端初始化失败: {e}")
            raise e

        # --- 修正事件处理器 ---
        # 如果找不到 WebhookEventHandler，我们可以手动实现简单的验证逻辑
        # 这里为了简化，暂时不依赖复杂的 EventHandler 类，而是自己在 FastAPI 中处理
        self.handler = None

    async def get_input(self) -> str:
        """等待飞书消息"""
        # 阻塞等待队列中的消息
        message = await self.message_queue.get()
        return message

    def print(self, message: str):
        """发送消息给用户 (此处仅为日志，实际发送需调用 API)"""
        logger.info(f"📤 [飞书] {message}")

    def run_server(self):
        """启动内置的 Web 服务器以接收飞书回调"""
        app = FastAPI()

        @app.post("/webhook/feishu")
        async def webhook(request: Request):
            body = await request.body()
            headers = request.headers

            # --- 简化处理：手动验证或直接处理 ---
            # 由于去掉了 WebhookEventHandler，我们需要自己处理验证
            # 注意：生产环境必须验证 headers 中的 signature

            # 这里简单地将收到的消息放入队列
            # 实际需解析 JSON body 获取 text
            try:
                import json
                data = json.loads(body)
                # 简单提取文本 (根据飞书事件结构可能不同)
                content = data.get('event', {}).get('message', {}).get('content', {})
                text = content.get('text', '')

                if text:
                    logger.info(f"📩 收到飞书消息: {text}")
                    # 将消息放入队列
                    await self.message_queue.put(text)
            except Exception as e:
                logger.error(f"解析飞书消息失败: {e}")

            return {"status": "ok"}

        logger.info(f"🚀 飞书回调服务启动在端口 {self.port}")
        # 启动 Uvicorn
        uvicorn.run(app, host="0.0.0.0", port=self.port, log_level="warning")