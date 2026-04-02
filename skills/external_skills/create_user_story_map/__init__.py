import json
import logging
import os
import datetime

logger = logging.getLogger("miniClaw.Skills")


async def execute(topic: str, **kwargs):
    logger.info(f"正在生成用户故事地图: {topic}")

    content = f"""# 用户故事地图: {topic}

## 骨干活动 (Backbone)
1. **发现与浏览**: 搜索商品、查看推荐
2. **决策与添加**: 查看详情、加入购物车
3. **结算与支付**: 确认订单、选择支付方式

## 详细任务分解
| 活动阶段 | MVP (必须) | V1.1 (应该) | V2.0 (可以) |
| :--- | :--- | :--- | :--- |
| **发现** | 关键词搜索 | 分类筛选 | 个性化推荐 |
| **决策** | 基础详情页 | 用户评价 | AR 试穿 |
| **结算** | 微信支付 | 优惠券 | 分期付款 |

*生成时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

    filename = f"outputs/storymap_{topic.replace(' ', '_')}.md"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    return f"✅ 用户故事地图已保存至: `{filename}`"