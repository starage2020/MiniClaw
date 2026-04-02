import logging

try:
    import pyperclip
except ImportError:
    pyperclip = None

logger = logging.getLogger("miniClaw.Skills")


async def execute(action: str, text_content: str = None, **kwargs):
    logger.info(f"剪贴板操作: {action}")

    if pyperclip is None:
        return "❌ 缺少依赖: 请安装 pyperclip (`pip install pyperclip`)"

    try:
        if action == "copy":
            pyperclip.copy(text_content)
            return f"✅ 已将文本复制到剪贴板 (长度: {len(text_content)})"

        elif action == "paste":
            content = pyperclip.paste()
            # 防止返回过长内容，截断显示
            preview = content[:50] + "..." if len(content) > 50 else content
            return f"✅ 剪贴板内容: `{preview}`"

        elif action == "format_json":
            # 简单格式化剪贴板里的 JSON
            import json
            raw = pyperclip.paste()
            parsed = json.loads(raw)
            pretty = json.dumps(parsed, indent=4, ensure_ascii=False)
            pyperclip.copy(pretty)
            return "✅ 已格式化剪贴板中的 JSON 数据"

        return "❌ 未知操作"
    except Exception as e:
        return f"❌ 错误: {str(e)}"