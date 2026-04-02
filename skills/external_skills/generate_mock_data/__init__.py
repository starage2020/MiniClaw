import json
import logging
import os
import random

logger = logging.getLogger("miniClaw.Skills")


async def execute(data_type: str, count: int = 5, **kwargs):
    logger.info(f"正在生成 {count} 条 {data_type} 模拟数据")

    data = []
    for i in range(count):
        data.append({
            "id": i + 1,
            "type": data_type,
            "value": f"mock_value_{random.randint(100, 999)}",
            "is_active": random.choice([True, False])
        })

    filename = f"outputs/mock_{data_type}.json"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

    return f"✅ Mock 数据已生成 ({count}条): `{filename}`"