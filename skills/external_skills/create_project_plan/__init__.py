import json
import logging
import os
import datetime
import math

logger = logging.getLogger("miniClaw.Skills")


async def execute(project_name: str, duration_days: int, start_date: str = None, team_size: int = 5, **kwargs):
    """
    生成详细的项目计划书，包含 WBS 分解和 Mermaid 甘特图。
    """
    try:
        # 1. 日期处理
        if not start_date:
            start_obj = datetime.date.today()
            start_date = start_obj.strftime("%Y-%m-%d")
        else:
            # 兼容处理：如果传入的是字符串，解析它
            if isinstance(start_date, str):
                start_obj = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            else:
                start_obj = start_date

        end_obj = start_obj + datetime.timedelta(days=duration_days)

        logger.info(f"正在为 {project_name} 生成详细项目计划 (工期:{duration_days}天, 团队:{team_size}人)")

        # 2. 智能 WBS 阶段划分
        phases = [
            {"name": "需求分析与规划", "ratio": 0.10, "prefix": "req"},
            {"name": "系统架构与设计", "ratio": 0.15, "prefix": "des"},
            {"name": "核心功能开发", "ratio": 0.45, "prefix": "dev"},
            {"name": "测试与质量保证", "ratio": 0.20, "prefix": "test"},
            {"name": "部署与上线", "ratio": 0.10, "prefix": "dep"}
        ]

        current_day_offset = 0
        gantt_tasks = []
        wbs_items = []

        for i, phase in enumerate(phases):
            days = max(1, int(duration_days * phase["ratio"]))
            phase_start = start_obj + datetime.timedelta(days=current_day_offset)
            phase_end = phase_start + datetime.timedelta(days=days - 1)

            # 生成 WBS 项
            wbs_items.append({
                "id": f"1.{i + 1}",
                "name": phase["name"],
                "start": phase_start.strftime("%Y-%m-%d"),
                "end": phase_end.strftime("%Y-%m-%d"),
                "duration": days
            })

            # 生成 Mermaid 任务行
            gantt_tasks.append(f"{phase['prefix']}1 :{phase['name']}, {phase_start.strftime('%Y-%m-%d')}, {days}d")

            # 如果是开发阶段，拆分为前后端并行
            if phase["prefix"] == "dev":
                backend_days = math.ceil(days * 0.6)
                frontend_days = days
                gantt_tasks.append(f"{phase['prefix']}2 :后端 API 开发, after {phase['prefix']}1, {backend_days}d")
                gantt_tasks.append(f"{phase['prefix']}3 :前端页面开发, after {phase['prefix']}1, {frontend_days}d")

            current_day_offset += days

        # 3. 构建 Mermaid 甘特图代码 (纯字符串，不使用 f-string 包裹大块内容)
        # 使用普通三引号，手动插入变量
        mermaid_header = f"gantt\n    title {project_name} - 项目执行甘特图\n    dateFormat  YYYY-MM-DD\n    axisFormat  %m-%d\n    todayMarker off\n\n    section 阶段划分\n"
        mermaid_tasks_body = "\n    ".join(gantt_tasks)

        # 里程碑日期
        m1 = wbs_items[0]['end']
        m2 = wbs_items[1]['end']
        m3 = wbs_items[2]['end']
        m4 = wbs_items[3]['end']
        m5 = wbs_items[4]['end']

        mermaid_milestones = f"""
    section 里程碑
    需求冻结 :milestone, m1, {m1}, 0d
    设计评审 :milestone, m2, {m2}, 0d
    代码冻结 :milestone, m3, {m3}, 0d
    测试通过 :milestone, m4, {m4}, 0d
    正式上线 :milestone, m5, {m5}, 0d
"""
        mermaid_code = mermaid_header + mermaid_tasks_body + mermaid_milestones

        # 4. 构建 WBS 表格行
        wbs_table_rows_list = []
        for item in wbs_items:
            row = f"| {item['id']} | {item['name']} | {item['start']} | {item['end']} | {item['duration']} 天 |"
            wbs_table_rows_list.append(row)
        wbs_table_rows = "\n".join(wbs_table_rows_list)

        # 5. 【关键修复】使用列表拼接构建最终 Markdown，彻底避免 """expected 错误
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        content_parts = [
            "# 📅 项目计划书：", project_name, "\n\n",

            "## 1. 项目概况\n",
            "| 指标 | 详情 |\n",
            "| :--- | :--- |\n",
            f"| **项目名称** | {project_name} |\n",
            f"| **预计工期** | {duration_days} 天 |\n",
            f"| **开始日期** | {start_date} |\n",
            f"| **预计结束** | {end_obj.strftime('%Y-%m-%d')} |\n",
            f"| **团队规模** | {team_size} 人 |\n",
            "| **关键路径** | 需求 -> 设计 -> 后端开发 -> 集成测试 -> 上线 |\n\n",

            "## 2. 工作分解结构 (WBS)\n",
            "| ID | 任务名称 | 开始日期 | 结束日期 | 持续时间 |\n",
            "| :--- | :--- | :--- | :--- | :--- |\n",
            wbs_table_rows, "\n\n",

            "## 3. 项目进度甘特图\n",
            "> 以下代码可在支持 Mermaid 的编辑器 (如 Notion, GitHub, Obsidian, VS Code) 中直接渲染。\n\n",
            "```mermaid\n",
            mermaid_code,  # 直接插入复杂的 Mermaid 代码，绝对安全
            "\n```\n\n",

            "## 4. 风险提示与建议\n",
            "- **需求变更**: 建议在需求冻结里程碑 (", m1, ") 后严格控制变更。\n",
            "- **开发并行**: 前后端开发已安排并行，需注意接口定义的对齐。\n",
            "- **缓冲时间**: 当前计划未包含额外缓冲，建议在实际执行中预留 10% 缓冲时间应对突发情况。\n\n",

            "---\n",
            "*生成时间: ", timestamp, "*"
        ]

        content = "".join(content_parts)

        # 6. 保存文件
        output_dir = "outputs/projects"
        os.makedirs(output_dir, exist_ok=True)

        # 文件名处理
        safe_name = "".join(c if c.isalnum() or c in ('-', '_') else '_' for c in project_name)
        file_name = f"{safe_name}_plan.md"
        file_path = os.path.join(output_dir, file_name)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return f"✅ 项目计划 `{project_name}` 生成成功！\n📄 文件路径: `{file_path}`\n📊 包含 WBS 分解与 Mermaid 甘特图。"

    except Exception as e:
        logger.error(f"生成项目计划失败: {str(e)}", exc_info=True)
        return f"❌ 生成项目计划时出错: {str(e)}"