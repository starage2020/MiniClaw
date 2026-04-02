import logging
import os
import re

logger = logging.getLogger("miniClaw.Skills")


async def execute(component_name: str, description: str, has_interaction: bool = True, **kwargs):
    """
    生成 React 组件的最终修复版。
    修复了因字符串中包含 % 或 {} 导致的格式化错误。
    """

    # --- 防御性编程：转义 description 中的 {} ---
    # 这是为了防止 description 里包含 { 或 }，导致 .format() 解析失败
    safe_description = description.replace('{', '{{').replace('}', '}}')

    try:
        logger.info("开始生成组件: %s", component_name)
    except Exception as e:
        print(f"[Logger Error] {e}")

    try:
        # 1. 校验与命名处理
        if not component_name:
            raise ValueError("组件名称不能为空")

        # 确保 PascalCase
        if not component_name[0].isupper():
            component_name = component_name[0].upper() + component_name[1:]

        # 生成文件名 (kebab-case)
        file_name = re.sub(r'(?<!^)(?=[A-Z])', '-', component_name).lower() + ".tsx"
        interface_name = f"{component_name}Props"

        # 2. 交互逻辑生成 (根据 has_interaction)
        state_logic = ""
        event_handler = ""
        button_logic = ""

        if has_interaction:
            state_logic = """
  const [score, setScore] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);

  const startGame = () => setIsPlaying(true);
  const endGame = () => setIsPlaying(false);
"""
            event_handler = "onClick={startGame}"
            button_logic = """{isPlaying ? (
            <div className="text-green-500">游戏进行中...</div>
          ) : (
            <button 
              onClick={startGame} 
              className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
            >
              开始游戏
            </button>
          )}"""
        else:
            button_logic = "<div>静态展示组件</div>"

        # 3. 构建黄金矿工游戏的代码模板
        # 注意：这里的 { 和 } 都需要处理，或者使用三重花括号 {{{}}} 在 format 中保留
        code_template = '''import React, {{ useState, useEffect, useRef }} from 'react';

interface {interface_name} {{
  initialScore?: number;
  targetScore?: number;
  className?: string;
}}

/**
 * 黄金矿工游戏组件
 * {safe_description}
 */
export const {component_name}: React.FC<{interface_name}> = ({{
  initialScore = 0,
  targetScore = 100,
  className = ""
}}) => {{
  {state_logic}

  // 模拟游戏画布引用
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // 游戏循环逻辑
  useEffect(() => {{
    if (!isPlaying) return;

    const interval = setInterval(() => {{
      // 这里放置游戏逻辑：钩子摆动、碰撞检测等
      // 为了演示，我们简单增加分数
      setScore(prev => {{
        const newScore = prev + Math.floor(Math.random() * 5);
        if (newScore >= targetScore) {{
          endGame();
          alert(`恭喜！达到目标分数 ${{targetScore}}`);
        }}
        return newScore;
      }});
    }}, 1000);

    return () => clearInterval(interval);
  }}, [isPlaying, targetScore]);

  return (
    <div className={{`w-full max-w-4xl mx-auto p-4 bg-gradient-to-b from-blue-100 to-blue-300 rounded-lg shadow-lg ${{className}}`}}>
      <h1 className="text-2xl font-bold text-center text-yellow-800 mb-4">🏆 黄金矿工</h1>

      <div className="flex justify-between items-center mb-4 p-3 bg-white bg-opacity-80 rounded">
        <div>分数: <span className="font-bold text-xl">{{score}}</span> / {targetScore}</div>
        <div>状态: <span className="font-medium">{{isPlaying ? '⛏️ 挖掘中' : '⏸️ 等待开始'}}</span></div>
      </div>

      <div className="relative border-4 border-brown-700 bg-amber-50 rounded-lg overflow-hidden" style={{height: "500px"}}>
        {{/* 游戏画布或背景 */}}
        <canvas 
          ref={{canvasRef}} 
          className="w-full h-full bg-cover bg-center"
          style={{backgroundImage: "url('https://via.placeholder.com/800x500?text=Mine+Background')"}}
        />

        <div className="absolute bottom-0 left-0 right-0 h-16 bg-green-600 flex items-center justify-center text-white font-bold">
          地面/矿井底部
        </div>

        {{/* 游戏控制按钮 */}}
        <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2">
          {{button_logic}}
        </div>
      </div>

      <p className="text-center text-sm text-gray-600 mt-2">
        点击开始模拟挖掘，分数达到目标即获胜。
      </p>
    </div>
  );
}};

export default {component_name};
'''

        # 4. 填充模板
        # 注意：我们需要将 safe_description 放入，同时保留代码中的 {{ 和 }} 语法
        # 这里使用字符串替换来处理，避免复杂的 format 嵌套
        final_code = (code_template
                      .replace('{interface_name}', interface_name)
                      .replace('{component_name}', component_name)
                      .replace('{state_logic}', state_logic)
                      .replace('{safe_description}', safe_description)
                      .replace('{targetScore}', '{{targetScore}}')  # 修复 JSX 中的插值
                      .replace('{button_logic}', button_logic)
                      )

        # 5. 保存文件
        output_dir = "outputs/components"
        os.makedirs(output_dir, exist_ok=True)
        file_path = os.path.join(output_dir, file_name)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(final_code)

        # 6. 生成文档
        md_filename = f"{file_name.replace('.tsx', '')}_usage.md"
        md_path = os.path.join(output_dir, md_filename)

        usage_doc = f"""# 🎮 游戏组件：{component_name}

已成功生成黄金矿工游戏组件。

- **文件位置**: `{file_path}`
- **功能描述**: {safe_description}

## 预览
![游戏预览](https://via.placeholder.com/400x200?text=Gold+Miner+Game)

## 代码逻辑
该组件实现了：
1. 分数状态管理
2. 游戏开始/结束状态切换
3. 模拟的挖掘逻辑（定时器）

> 注意：这是一个基础框架，你可以扩展 Canvas 绘图逻辑来绘制钩子和金块。
"""

        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(usage_doc)

        # --- 最终返回：确保路径安全 ---
        # 转义路径中的 % 符号（虽然路径通常没有，但为了绝对安全）
        safe_file_path = file_path.replace('%', '%%')
        safe_md_path = md_path.replace('%', '%%')

        return f"""✅ **组件生成成功！**

📁 **文件路径**: `{safe_file_path}`
📘 **使用文档**: `{safe_md_path}`

你可以将此组件集成到你的 React 项目中。为了在 Windows 上运行，建议使用 Vite 或 Create React App 启动开发服务器。

<<HANDOVER: user>>"""

    except Exception as e:
        error_msg = str(e).replace('%', '%%')  # 转义错误信息中的 %
        logger.error("组件生成失败: %s", error_msg)
        return f"❌ 生成失败: {error_msg}"