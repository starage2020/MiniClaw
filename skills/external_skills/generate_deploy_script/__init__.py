import json
import logging
import os

logger = logging.getLogger("miniClaw.Skills")


async def execute(project_name: str, server_ip: str = "YOUR_SERVER_IP", **kwargs):
    logger.info(f"正在生成 {project_name} 的部署脚本")

    script = f"""#!/bin/bash
set -e
echo "🚀 开始部署 {project_name}..."
git pull origin main
pip install -r requirements.txt
sudo systemctl restart {project_name}
echo "✅ {project_name} 部署完成!"
"""

    filename = f"outputs/deploy_{project_name}.sh"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(script)
    os.chmod(filename, 0o755)

    return f"✅ 部署脚本已生成 (可执行): `{filename}`"