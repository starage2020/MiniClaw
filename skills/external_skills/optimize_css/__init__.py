import json
import logging

logger = logging.getLogger("miniClaw.Skills")


async def execute(style_desc: str, framework: str, **kwargs):
    logger.info(f"正在生成 {framework} 样式")

    if framework == "tailwind":
        result = "bg-red-500 hover:bg-red-700 text-white font-bold py-2 px-4 rounded transition-colors"
        return f"✅ Tailwind 类名: `{result}`"
    else:
        result = """
.button-custom {
  background-color: #ef4444;
  color: white;
  border-radius: 0.25rem;
  transition: background-color 0.3s;
}
.button-custom:hover {
  background-color: #b91c1c;
}
"""
        return f"✅ CSS 代码:\n```css\n{result}\n```"