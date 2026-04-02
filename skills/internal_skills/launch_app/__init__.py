import subprocess
import logging
import platform
import os

logger = logging.getLogger("miniClaw.Skills")


async def execute(app_name: str, **kwargs):
    logger.info(f"启动应用: {app_name}")

    sys_platform = platform.system()
    os_name = os.name

    # 定义应用映射表
    # 新增了 'WSL' 策略：通过 cmd.exe 调用 Windows 命令
    apps = {
        "chrome": {
            "Windows": "start chrome",
            "WSL": "cmd.exe /c start chrome",  # 关键：调用 Windows 的 start 命令
            "Darwin": "open -a 'Google Chrome'",
            "Linux": "google-chrome"
        },
        "edge": {
            "Windows": "start msedge",
            "WSL": "cmd.exe /c start msedge",
            "Darwin": "open -a 'Microsoft Edge'",
            "Linux": "microsoft-edge"
        },
        "notepad": {
            "Windows": "notepad",
            "WSL": "cmd.exe /c notepad",
            "Darwin": "open -a TextEdit",
            "Linux": "gedit"
        },
        "calculator": {
            "Windows": "calc",
            "WSL": "cmd.exe /c calc",
            "Darwin": "open -a Calculator",
            "Linux": "gnome-calculator"
        },
        "vscode": {
            "Windows": "code",
            "WSL": "cmd.exe /c code",  # 假设你安装了 Windows 版 VSCode 并配置了 PATH
            "Darwin": "code",
            "Linux": "code"
        },
        "terminal": {
            "Windows": "cmd",
            "WSL": "cmd.exe /c cmd",  # 在 Windows 打开 cmd
            "Darwin": "open -a Terminal",
            "Linux": "gnome-terminal"
        }
    }

    try:
        app_key = app_name.lower()

        if app_key not in apps:
            return f"❌ 未知应用: {app_name}。支持: {', '.join(apps.keys())}"

        # --- 智能检测 WSL ---
        target_os = sys_platform

        if sys_platform == "Linux":
            # 检查是否在 WSL 中 (通过检查 /proc/version 是否包含 Microsoft)
            try:
                with open('/proc/version', 'r') as f:
                    if 'microsoft' in f.read().lower():
                        target_os = "WSL"
                        logger.info("🐧 检测到 WSL 环境，将使用 Windows 互操作模式")
            except Exception:
                pass  # 如果读不到文件，默认按普通 Linux 处理

        # 获取命令
        cmd = apps[app_key].get(target_os)

        # 降级策略：如果 WSL 没配置特定命令，尝试降级到 Windows (如果能互通) 或 Linux
        if not cmd and target_os == "WSL":
            cmd = apps[app_key].get("Windows")

        if cmd:
            logger.info(f"执行命令 ({target_os}): {cmd}")
            # shell=True 是必须的，因为我们需要 cmd.exe 来解析 /c start
            subprocess.Popen(cmd, shell=True)
            return f"✅ 操作成功：已向操作系统发送启启动命令: {app_name} (应该已经打开了。请检查您的桌面窗口。,模式: {target_os})"
        else:
            return f"❌ 当前系统 ({sys_platform}) 暂不支持启动 {app_name}"

    except Exception as e:
        logger.error(f"启动失败: {str(e)}")
        return f"❌ 启动异常: {str(e)}"