import asyncio
import logging
import sys
import os

# 确保能导入本地模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from skills.registry import skill_registry
from core.runner import ReActAgentEngine
from models.silicon_flow import SiliconFlowModel

# 👇 导入适配器
from adapters.base import BaseAdapter
from adapters.console import ConsoleAdapter
from adapters.feishu import FeishuAdapter

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("miniClaw")


async def run_system(adapter: BaseAdapter):
    """核心系统循环"""
    logger.info("🚀 启动 MiniClaw 核心引擎...")

    # 1. 加载技能
    try:
        skill_registry.load_all()
        logger.info(f"✅ 已加载 {len(skill_registry.tools)} 个原子技能")
    except Exception as e:
        logger.error(f"❌ 技能加载失败: {e}")
        return

    # 2. 初始化引擎
    try:
        engine = ReActAgentEngine(
            session_id="multi_channel_session",
            config_path="config/agents.yaml",
            max_iterations=15
        )
        logger.info("✅ ReAct 引擎初始化成功")
    except Exception as e:
        logger.error(f"❌ 引擎启动失败: {e}")
        return

    # 3. 发送欢迎语
    adapter.print_welcome()

    # 4. 主循环
    try:
        while True:
            # 👇 从当前适配器获取输入（支持多路复用）
            txt = await adapter.get_input()
            txt_stripped = txt.strip()

            # 👇 处理命令
            command_result = adapter.handle_command(txt, engine)

            if command_result is False:
                break
            elif command_result is True:
                continue
            elif not txt_stripped:
                continue

            # 👇 核心 AI 处理
            logger.info(f"🧠 思考中...")
            resp = await engine.run(txt_stripped)

            # 👇 输出结果
            adapter.print(f"\n🤖 AI: {resp}\n")

    except KeyboardInterrupt:
        adapter.print("\n⚠️ 检测到中断")
    finally:
        await SiliconFlowModel.close_client()


def main():
    # --- 配置区域 ---
    USE_CONSOLE = True
    USE_FEISHU = False  # 设置为 True 开启飞书
    FEISHU_APP_ID = "cli_xxxxx"
    FEISHU_APP_SECRET = "xxxxx"

    # --- 启动逻辑 ---
    adapters = []

    if USE_CONSOLE:
        adapters.append(ConsoleAdapter())

    if USE_FEISHU:
        feishu_adapter = FeishuAdapter(FEISHU_APP_ID, FEISHU_APP_SECRET)
        adapters.append(feishu_adapter)
        # 飞书需要后台运行 Web 服务器，这里简单演示，生产环境建议用多进程
        # asyncio.create_task(run_system(feishu_adapter))

    if not adapters:
        logger.error("❌ 未启用任何通道")
        return

    # 简单演示：如果同时启用，这里需要更复杂的事件循环管理
    # 这里为了演示清晰，优先运行控制台，飞书作为后台服务
    if USE_FEISHU:
        # 实际部署时，飞书服务通常作为独立进程或线程运行
        # 这里仅作示意
        pass

    # 运行主系统（以第一个适配器为主，实际多通道需要更复杂的队列管理）
    if USE_CONSOLE:
        asyncio.run(run_system(ConsoleAdapter()))
    elif USE_FEISHU:
        # 飞书模式下，需要同时启动 Web 服务器
        feishu = FeishuAdapter(FEISHU_APP_ID, FEISHU_APP_SECRET)
        # 实际代码需要用 asyncio.gather 同时运行 Web 服务和 AI 循环
        # 这里简化处理
        pass


if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    main()