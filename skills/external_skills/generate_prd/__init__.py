import json
import logging
import os
import datetime

logger = logging.getLogger("miniClaw.Skills")


async def execute(product_name: str, requirements: str, **kwargs):
    logger.info(f"正在生成 PRD: {product_name}")

    content = f"""# 产品需求文档 (PRD): {product_name}

## 1. 项目背景
{requirements}

## 2. 产品目标
- 解决用户核心痛点
- 提升用户体验与留存
- 验证商业模式可行性

## 3. 用户故事 (User Stories)
| ID | 角色 | 需求 | 价值 | 优先级 |
|----|------|------|------|--------|
| US-01 | 普通用户 | 能够快速注册登录 | 降低使用门槛 | P0 |
| US-02 | 普通用户 | 能够发送文字/图片消息 | 核心沟通功能 | P0 |

## 4. 功能列表
- [ ] **核心功能**: 用户认证、即时通讯
- [ ] **辅助功能**: 设置、关于我们

*生成时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

    filename = f"outputs/prd_{product_name.replace(' ', '_')}.md"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    return f"✅ PRD 文档已生成并保存至: `{filename}`"