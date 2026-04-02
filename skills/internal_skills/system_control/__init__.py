import logging
import os
import platform
import subprocess

logger = logging.getLogger("miniClaw.Skills")


async def execute(action: str, message: str = None, volume_level: int = None, **kwargs):
    logger.info(f"系统控制: {action}")

    system = platform.system()

    try:
        if action == "notify":
            if system == "Darwin":  # macOS
                os.system(f"osascript -e 'display notification \"{message}\" with title \"MiniClaw\"'")
            elif system == "Windows":
                # Windows 需要安装 win10toast 或使用其他方法，这里简化处理
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, message, "MiniClaw", 0)
            else:  # Linux
                os.system(f'notify-send "MiniClaw" "{message}"')
            return f"✅ 已发送系统通知: {message}"

        elif action == "set_volume":
            # 这是一个简化示例，实际音量控制需要更复杂的库 (如 pyautogui 或 OS 特定命令)
            return f"ℹ️ 模拟调节音量到: {volume_level}%"

        elif action == "lock_screen":
            if system == "Darwin":
                subprocess.run(
                    ["/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession", "-suspend"])
            elif system == "Windows":
                subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
            return "✅ 屏幕已锁定"

        return "❌ 未知操作"
    except Exception as e:
        return f"❌ 操作失败: {str(e)}"