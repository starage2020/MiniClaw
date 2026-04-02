import json
import logging
import subprocess
import tempfile
import os

logger = logging.getLogger("miniClaw.Skills")


async def execute(code: str, **kwargs):
    logger.info("正在执行 Python 代码")

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        temp_path = f.name

    try:
        result = subprocess.run(['python', temp_path], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return f"✅ 执行成功:\n{result.stdout}"
        else:
            return f"❌ 执行失败:\n{result.stderr}"
    except Exception as e:
        return f"❌ 系统错误: {str(e)}"
    finally:
        os.unlink(temp_path)