# 🦀 MiniClaw - 轻量级多智能体协作框架 (Multi-Agent Framework)



MiniClaw 是一个由开源轻量级 AI 智能体框架。它旨在通过简洁的架构实现复杂的多智能体（Multi-Agent）协作、自主规划（ReAct）与工具调用。



本框架代码结构清晰，模块化程度高，支持内嵌工具与用户自定义扩展。采用 Apache 2.0 开源协议，允许自由使用、修改和分发，非常适合项目集成。







📂 代码结构概览



MiniClaw 采用了标准的分层架构设计，代码组织清晰，易于维护和扩展。



```text

miniClaw/

├── adapters/          # 📡 通道适配层：负责输入输出，支持多平台接入

│   ├── base.py

│   ├── console.py     # 控制台交互

│   └── feishu.py      # 飞书机器人接入

│

├── config/            # ⚙️ 配置管理层：集中管理配置与提示词

│   ├── agents.yaml    # Agent 角色定义

│   ├── prompts.py     # 系统提示词模板

│   └── settings.py    # 全局配置

│

├── core/              # ⚛️ 核心引擎层：智能体运行与状态管理

│   ├── gateway.py     # 网关，负责请求分发

│   ├── memory.py      # 内存管理，存储会话上下文

│   └── runner.py      # 运行器，控制智能体循环

│

├── models/            # 🧠 模型管理层：对接大语言模型

│   ├── base.py

│   └── silicon_flow.py# 支持 DeepSeek 等高性能模型

│

├── skills/            # 🛠️ 技能管理层：工具调用与注册中心

│   ├── external_skills/ # 外部扩展技能 (15+)

│   ├── internal_skills/ # 内置核心技能 (4个)

│   ├── __init__.py

│   └── registry.py    # 技能注册表

│

├── utils/             # 🛠️ 工具类：通用辅助功能

│   ├── context_manager.py # 上下文管理

│   └── logger.py      # 日志记录

│

├── main.py            # 🚀 入口文件

├── LICENSE            # 📄 Apache License 2.0

└── requirements.txt   # 📦 依赖列表
```




🚀 核心特性

🧠 多智能体动态编排：支持 Project Manager, Product Manager, DevOps 等多种角色智能体协作，通过 Router 自动路由意图。

🛠️ 强大的工具调用 (Function Calling)：

内置技能 (4个)：clipboard_tool, system_control, manage_files, launch_app。

扩展技能 (15+个)：涵盖开发、运维、设计等领域（如 generate_dockerfile, generate_prd）。

用户自定义：支持用户轻松编写并注册自己的 Skills。

📖 持久化会话：基于 ContextManager 实现的多轮对话记忆，支持上下文清理与历史追溯。

⚡ 高性能推理：支持对接高性能 LLM（如 DeepSeek-V3, SiliconFlow），实现毫秒级响应。

🛡️ 系统健壮性：内置异常熔断机制，防止死循环，确保系统级错误不污染对话上下文。

🤖 智能体团队配置 (agents.yaml)
本配置文件定义了多智能体协作系统中的角色、路由规则及工具权限。系统采用纯动态工具注入模式，确保每个智能体仅加载其所需的特定技能。
⚙️ 配置核心逻辑
动态工具注入：
移除了硬编码的工具描述列表。
在 system_prompt 中使用 {tool_definitions} 占位符。
运行时，Runner 会根据 tools 字段自动注入对应的工具定义。
角色路由：
默认智能体 (is_default: true)：当用户输入无法匹配特定关键词时，由默认智能体（通常为项目经理）进行初步分析和分发。
关键词匹配 (routing_keywords)：系统根据关键词将任务精准分发给对应的子智能体。
工具权限隔离：
每个智能体拥有独立的 tools 列表，ID 必须与 skill_registry 中的定义完全一致。

🤖 大模型接入配置 (settings.xml)
在运行智能体之前，请务必配置 settings.xml 文件以接入对应的大模型服务。
配置说明：
API Key：填入硅基流动的api key(当前版本仅支持硅基流动接入大模型)。

📜 开源协议

本项目采用 Apache License 2.0 开源协议。

这意味着您可以：

免费使用：无论是个人项目还是商业产品均可免费使用。

自由修改：您可以修改源代码以满足您的特定需求。

再分发：您可以分发修改后的版本（需包含原版权声明和变更说明）。

注意：Apache 2.0 是一个宽松的协议，但要求保留原版权和许可声明。详情请参阅 LICENSE 文件。

🏗️ 架构设计亮点

解耦设计：adapters 与 core 分离，方便替换前端交互界面（如从控制台切换到飞书）。

技能即插即用：通过 skills/registry.py 实现技能的自动发现与加载，新增工具只需编写 Python 函数并装饰即可。

模型无关性：models/ 目录下的 base.py 定义了统一接口，轻松切换不同的 LLM 供应商。

🚀 快速开始

安装依赖：

```bash
pip install -r requirements.txt
```


运行项目：

```bash
python main.py
```
开始对话：

系统启动后，输入 你好 或 打开浏览器 即可体验智能体协作。

### 📸 运行日志示例

下图展示了系统运行时的控制台输出，包括 HTTP 请求、API 响应状态以及智能体的调度过程（当前场景初始指派为 `computer_butler`）：

![系统运行日志截图](images/runtime_log.png)


🤝 贡献

欢迎提交 Issue 或 Pull Request！无论是修复 Bug、添加新功能还是改进文档，我们都热烈欢迎。

##作者：RayLin

目标：打造一个简单、高效、可扩展的 AI 智能体开发框架。



