import json
import logging
import os

logger = logging.getLogger("miniClaw.Skills")


async def execute(function_name: str, logic_desc: str, **kwargs):
    logger.info(f"正在生成 {function_name} 的测试套件")

    code = f"""import pytest

def test_{function_name}_normal():
    # 正常场景测试
    pass

def test_{function_name}_edge_case():
    # 边界测试
    pass

def test_{function_name}_invalid():
    # 异常测试
    with pytest.raises(ValueError):
        pass
"""

    filename = f"outputs/test_{function_name}.py"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(code)

    return f"✅ 测试套件已生成: `{filename}`"