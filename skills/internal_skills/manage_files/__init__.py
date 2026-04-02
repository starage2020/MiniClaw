import os
import shutil
import logging
from pathlib import Path

logger = logging.getLogger("miniClaw.Skills")


async def execute(action: str, source_path: str, target_path: str = None, **kwargs):
    """
    执行文件操作
    action: create_folder, move_file, clean_downloads
    """
    logger.info(f"执行文件操作: {action} on {source_path}")

    try:
        if action == "create_folder":
            path = Path(source_path).expanduser()
            path.mkdir(parents=True, exist_ok=True)
            return f"✅ 文件夹已创建: `{path}`"

        elif action == "move_file":
            src = Path(source_path).expanduser()
            dst = Path(target_path).expanduser()
            if dst.is_dir():
                dst = dst / src.name
            shutil.move(str(src), str(dst))
            return f"✅ 文件已移动: `{src.name}` -> `{dst}`"

        elif action == "clean_downloads":
            downloads = Path.home() / "Downloads"
            count = 0
            for item in downloads.iterdir():
                if item.is_file() and item.suffix in ['.tmp', '.log', '.bak']:
                    item.unlink()
                    count += 1
            return f"✅ 清理完成，删除了 {count} 个临时文件。"

        return "❌ 未知操作"
    except Exception as e:
        return f"❌ 操作失败: {str(e)}"