import json
import logging
import os
import time

logger = logging.getLogger("miniClaw.Skills")


async def execute(system_desc: str, diagram_type: str, **kwargs):
    logger.info(f"正在生成 {diagram_type} 架构图")

    content = f"""
{diagram_type}
    title {system_desc[:30]}...
    subgraph Client
        A[用户端]
    end
    subgraph Gateway
        B[API 网关]
    end
    subgraph Services
        C[业务服务 A]
        D[业务服务 B]
    end
    subgraph Data
        E[(主数据库)]
        F[(缓存 Redis)]
    end
    A --> B
    B --> C
    B --> D
    C --> E
    D --> F
    note right of E: {system_desc[:50]}...
"""

    filename = f"outputs/arch_{diagram_type}_{int(time.time())}.mmd"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    return f"✅ Mermaid 图表代码已生成: `{filename}`"