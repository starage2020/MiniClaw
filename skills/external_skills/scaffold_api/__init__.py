import json
import logging
import os

logger = logging.getLogger("miniClaw.Skills")


async def execute(endpoint: str, method: str, description: str, **kwargs):
    logger.info(f"正在生成 API: {method} {endpoint}")

    safe_name = endpoint.replace('/', '_').strip('_')

    code = f"""from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

class RequestModel(BaseModel):
    data: str

class ResponseModel(BaseModel):
    success: bool
    message: str

@router.{method.lower()}("{endpoint}", summary="{description}")
async def handle_request(data: RequestModel):
    # TODO: 实现业务逻辑
    return ResponseModel(success=True, message="OK")
"""

    filename = f"outputs/api_{safe_name}.py"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(code)

    return f"✅ API 骨架代码已生成: `{filename}`"