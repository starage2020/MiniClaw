import json
import logging
import os

logger = logging.getLogger("miniClaw.Skills")


async def execute(language: str, app_port: int, **kwargs):
    logger.info(f"正在生成 {language} 的 Dockerfile")

    templates = {
        "python": f"""FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE {app_port}
CMD ["python", "main.py"]
""",
        "node": f"""FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
EXPOSE {app_port}
CMD ["node", "server.js"]
"""
    }

    content = templates.get(language, "# Unsupported language")
    filename = f"outputs/Dockerfile.{language}"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    return f"✅ Dockerfile 已生成: `{filename}`"