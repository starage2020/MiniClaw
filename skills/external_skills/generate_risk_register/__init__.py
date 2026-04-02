import json
import logging
import os
import datetime

logger = logging.getLogger("miniClaw.Skills")

# 预定义的行业风险知识库 (简化版)
RISK_KNOWLEDGE_BASE = {
    "default": [
        {"desc": "需求范围蔓延 (Scope Creep)", "cat": "范围", "prob": 4, "imp": 5,
         "mit": "建立严格的变更控制流程 (CCB)，所有变更需签字确认。"},
        {"desc": "关键技术人员流失", "cat": "资源", "prob": 3, "imp": 5,
         "mit": "实行结对编程，强制文档化，建立人才备份机制。"},
        {"desc": "第三方依赖服务不稳定", "cat": "技术", "prob": 3, "imp": 4,
         "mit": "设计熔断降级机制，寻找备用供应商，增加本地缓存。"},
        {"desc": "测试时间被压缩", "cat": "进度", "prob": 4, "imp": 4,
         "mit": "尽早引入自动化测试，采用持续集成 (CI)，预留缓冲时间。"}
    ],
    "ai": [
        {"desc": "模型训练效果未达预期", "cat": "技术", "prob": 4, "imp": 5,
         "mit": "提前进行 PoC 验证，准备多套模型方案，设定明确的验收指标。"},
        {"desc": "数据质量差或标注成本高", "cat": "数据", "prob": 5, "imp": 4,
         "mit": "早期进行数据探查，引入半自动标注工具，清洗数据管道。"}
    ],
    "finance": [
        {"desc": "安全合规审计不通过", "cat": "合规", "prob": 3, "imp": 5,
         "mit": "邀请安全专家早期介入，定期进行渗透测试，严格遵循 PCI-DSS 等标准。"},
        {"desc": "高并发下交易数据不一致", "cat": "技术", "prob": 2, "imp": 5,
         "mit": "采用分布式事务方案 (TCC/Saga)，加强压力测试和数据对账机制。"}
    ],
    "ecommerce": [
        {"desc": "大促期间流量激增导致宕机", "cat": "运维", "prob": 3, "imp": 5,
         "mit": "提前进行全链路压测，配置自动弹性伸缩 (Auto Scaling)，准备限流预案。"},
        {"desc": "库存超卖问题", "cat": "业务", "prob": 3, "imp": 4,
         "mit": "使用 Redis Lua 脚本扣减库存，数据库层加乐观锁。"}
    ]
}


async def execute(project_type: str, context: str = "无特殊背景", **kwargs):
    logger.info(f"正在分析 {project_type} ({context}) 的项目风险")

    # 1. 匹配风险库
    base_risks = RISK_KNOWLEDGE_BASE.get("default", [])
    specific_risks = []

    p_type_lower = project_type.lower()
    if "ai" in p_type_lower or "模型" in p_type_lower or "大模型" in p_type_lower:
        specific_risks.extend(RISK_KNOWLEDGE_BASE.get("ai", []))
    elif "金融" in p_type_lower or "支付" in p_type_lower or "bank" in p_type_lower or "银行" in p_type_lower:
        specific_risks.extend(RISK_KNOWLEDGE_BASE.get("finance", []))
    elif "电商" in p_type_lower or "零售" in p_type_lower or "商城" in p_type_lower:
        specific_risks.extend(RISK_KNOWLEDGE_BASE.get("ecommerce", []))

    all_risks = base_risks + specific_risks

    # 2. 根据上下文微调 (简单逻辑：如果工期紧，提高进度类风险的概率)
    if "紧" in context or "快" in context or "急" in context or "短" in context:
        for r in all_risks:
            if r["cat"] == "进度":
                r["prob"] = min(5, r["prob"] + 1)

    # 3. 计算风险值并排序 (Exposure = Probability * Impact)
    processed_risks = []
    for i, r in enumerate(all_risks):
        exposure = r["prob"] * r["imp"]
        level = "高" if exposure >= 15 else ("中" if exposure >= 8 else "低")
        processed_risks.append({
            "id": f"R{i + 1:02d}",
            "desc": r["desc"],
            "category": r["cat"],
            "prob": r["prob"],
            "impact": r["imp"],
            "exposure": exposure,
            "level": level,
            "mitigation": r["mit"],
            "contingency": f"若风险发生，立即启动应急预案：{r['mit']} 的备选方案，并上报项目指导委员会。"
        })

    # 按风险值降序排列
    processed_risks.sort(key=lambda x: x["exposure"], reverse=True)

    # 4. 生成表格内容
    table_rows = ""
    high_risks_alert = []

    for r in processed_risks:
        table_rows += f"| {r['id']} | {r['desc']} | {r['category']} | {r['prob']} | {r['impact']} | **{r['exposure']}** | {r['level']} | {r['mitigation']} |\n"
        if r['level'] == "高":
            high_risks_alert.append(f"- 🔴 **{r['desc']}** (风险值:{r['exposure']})")

    # 5. 构建报告 (已修复变量引用错误)
    content = f"""# ⚠️ 项目风险登记册 (Risk Register)

**项目类型**: {project_type}  
**背景约束**: {context}  
**生成日期**: {datetime.datetime.now().strftime('%Y-%m-%d')}

## 1. 高风险预警 (Top Risks)
{chr(10).join(high_risks_alert) if high_risks_alert else "- ✅ 当前未发现极高风险，但仍需保持警惕。"}

## 2. 详细风险登记册
> 评分标准: 概率/影响 (1-5 分), 风险值 = 概率 × 影响

| ID | 风险描述 | 类别 | 概率 | 影响 | 风险值 | 等级 | 缓解措施 (Mitigation) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
{table_rows}

## 3. 应对策略说明
- **缓解措施 (Mitigation)**: 在风险发生前采取的预防措施，旨在降低概率或影响。
- **应急计划 (Contingency)**: 风险一旦发生后立即执行的补救方案。
- **监控频率**: 
  - 高风险: 每日站会跟踪。
  - 中风险: 每周周报回顾。
  - 低风险: 每月审查。

---
*本登记册由 AI 项目经理基于行业最佳实践生成，建议结合项目实际情况进行调整。*
"""

    # 6. 保存文件
    safe_type = "".join([c for c in project_type if c.isalnum() or c in (' ', '_', '-')]).strip().replace(' ', '_')
    filename = f"outputs/risks_{safe_type}.md"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    high_count = len(high_risks_alert)
    return f"✅ 风险登记册已生成！\n📄 文件路径: `{filename}`\n⚠️ 发现 **{high_count}** 个高风险项，请重点关注。\n📊 共识别 {len(processed_risks)} 个潜在风险。"