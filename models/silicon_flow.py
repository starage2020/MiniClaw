import httpx
import json
import logging
import asyncio
from typing import List, Dict, Optional
from config.settings import settings
from .base import BaseLLM

logger = logging.getLogger("miniClaw.LLM")


class SiliconFlowModel(BaseLLM):
    # 类变量，用于共享客户端实例
    _client: Optional[httpx.AsyncClient] = None

    def __init__(self):
        self.api_key = settings.SILICON_API_KEY
        self.base_url = "https://api.siliconflow.cn/v1/chat/completions"
        self.model_name = settings.PRIMARY_MODEL
        # 【关键修复】将超时时间设置为 300 秒 (5 分钟)
        # 原因：生成系统架构图 (Mermaid) 和数据库 Schema (SQL) 需要较长的推理时间和输出时间
        # 60 秒对于复杂任务往往不够，容易导致 ReadTimeout
        self.timeout_seconds = 300.0

    async def chat(self, messages: List[Dict], tools: Optional[List[Dict]] = None) -> Dict:
        # ✅ 懒加载：如果客户端不存在，则创建它
        # 注意：这里每次初始化都使用新的 timeout 配置，确保修改生效
        if SiliconFlowModel._client is None:
            logger.info(f"初始化 HTTPX 客户端 (Timeout: {self.timeout_seconds}s)...")
            SiliconFlowModel._client = httpx.AsyncClient(
                timeout=self.timeout_seconds,
                limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # ✅ 核心修复：构建符合 OpenAI/SiliconFlow 标准的 Payload
        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
        }

        # 只有当 tools 存在时才添加相关字段
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"  # 让模型自动决定是否调用

        # ✅ 重试机制：针对网络波动导致的超时进行最多 2 次重试
        max_retries = 2
        attempt = 0

        while attempt <= max_retries:
            try:
                logger.info(f"正在请求模型: {self.model_name} (尝试 {attempt + 1}/{max_retries + 1})")

                # 调试：打印即将发送的请求体 (注意脱敏敏感信息)
                # 为了日志清晰，这里只打印结构，实际生产环境注意不要打印完整的 API Key
                # 如果消息太长，截断打印
                debug_payload = payload.copy()
                if len(str(debug_payload)) > 5000:
                    logger.debug(f"请求体预览 (截断): {json.dumps(debug_payload, ensure_ascii=False)[:5000]}...")
                else:
                    logger.debug(f"请求体预览: {json.dumps(debug_payload, ensure_ascii=False, indent=2)}")

                response = await SiliconFlowModel._client.post(
                    self.base_url,
                    json=payload,
                    headers=headers
                )

                # ✅ 增强调试
                logger.info(f"API 响应状态码: {response.status_code}")

                # 如果报错，打印响应内容以便排查
                if response.status_code != 200:
                    logger.error(f"API 错误响应: {response.text}")

                # 记录响应内容 (注意日志大小)
                resp_text = response.text
                if len(resp_text) > 2000:
                    logger.info(f"API 响应内容 (截断): {resp_text[:2000]}...")
                else:
                    logger.info(f"API 响应内容: {resp_text}")

                response.raise_for_status()
                result = response.json()

                # ✅ 修复：处理响应结构
                if "choices" not in result or len(result["choices"]) == 0:
                    raise ValueError("API 响应中没有找到 'choices' 字段或结果为空")

                choice = result["choices"][0]["message"]

                return {
                    "content": choice.get("content"),
                    # SiliconFlow/OpenAI 返回的 tool_calls 格式通常是一个列表
                    "tool_calls": choice.get("tool_calls")
                }

            except httpx.ReadTimeout as e:
                logger.warning(f"⚠️ 请求超时 (ReadTimeout): {e}. 当前超时设置：{self.timeout_seconds}s")
                attempt += 1
                if attempt > max_retries:
                    logger.error("❌ 达到最大重试次数，最终因超时而失败。建议增加 timeout 设置或简化 Prompt。")
                    raise e
                wait_time = 2 ** attempt
                logger.info(f"⏳ 等待 {wait_time} 秒后重试...")
                await asyncio.sleep(wait_time)

            except httpx.ConnectError as e:
                logger.warning(f"⚠️ 连接错误 (ConnectError): {e}")
                attempt += 1
                if attempt > max_retries:
                    logger.error("❌ 达到最大重试次数，最终因连接错误而失败。")
                    raise e
                wait_time = 2 ** attempt
                logger.info(f"⏳ 等待 {wait_time} 秒后重试...")
                await asyncio.sleep(wait_time)

            except httpx.HTTPStatusError as e:
                # HTTP 状态码错误 (如 401, 429, 500) 通常不重试，直接抛出
                logger.error(f"HTTP 请求失败: {e.response.status_code} - {e.response.text}")
                raise e

            except Exception as e:
                # 其他未知错误
                logger.error(f"❌ 模型调用发生未知错误: {type(e).__name__} - {str(e)}", exc_info=True)
                raise e

        # 理论上不会执行到这里，除非逻辑有误
        return {"content": "", "tool_calls": []}

    @classmethod
    async def close_client(cls):
        """在程序退出时调用此方法关闭客户端"""
        if cls._client is not None:
            await cls._client.aclose()
            cls._client = None
            logger.info("HTTPX 客户端已关闭")