# 🦀 MiniClaw - Lightweight Multi-Agent Collaboration Framework
MiniClaw is an open-source, lightweight AI agent framework. It is designed to implement complex multi-agent collaboration, autonomous planning (ReAct), and tool invocation through a concise architecture.
The framework features a clear code structure and high modularity, supporting both embedded tools and user-defined extensions. Licensed under Apache 2.0, it allows for free use, modification, and distribution, making it ideal for project integration.
📂 Project Structure Overview
MiniClaw adopts a standard layered architecture design, ensuring the code is organized, easy to maintain, and extend.




```text
miniClaw/
├── adapters/          # 📡 Adapter Layer: Handles I/O, supports multi-platform access
│   ├── base.py
│   ├── console.py     # Console interaction
│   └── feishu.py      # Feishu (Lark) bot integration
│
├── config/            # ⚙️ Configuration Layer: Centralized config & prompts
│   ├── agents.yaml    # Agent role definitions
│   ├── prompts.py     # System prompt templates
│   └── settings.py    # Global settings
│
├── core/              # ⚛️ Core Engine: Agent runtime & state management
│   ├── gateway.py     # Gateway for request distribution
│   ├── memory.py      # Memory management, stores session context
│   └── runner.py      # Runner, controls the agent loop
│
├── models/            # 🧠 Model Layer: Interfaces with LLMs
│   ├── base.py
│   └── silicon_flow.py# Supports high-performance models like DeepSeek
│
├── skills/            # 🛠️ Skill Layer: Tool invocation & registry
│   ├── external_skills/ # External extended skills (15+)
│   ├── internal_skills/ # Built-in core skills (4)
│   ├── __init__.py
│   └── registry.py    # Skill registry
│
├── utils/             # 🛠️ Utilities: Common helper functions
│   ├── context_manager.py # Context management
│   └── logger.py      # Logging
│
├── main.py            # 🚀 Entry point
├── LICENSE            # 📄 Apache License 2.0
└── requirements.txt   # 📦 Dependencies

```

🚀 Core Features

🧠 Dynamic Multi-Agent Orchestration: Supports collaboration between various roles like Project Manager, Product Manager, and DevOps. The Router automatically routes intents.

🛠️ Powerful Function Calling:
Built-in Skills (4): clipboard_tool, system_control, manage_files, launch_app.
Extended Skills (15+): Covering development, operations, design, etc. (e.g., generate_dockerfile, generate_prd).
User Defined: Supports users easily writing and registering their own Skills.

📖 Persistent Sessions: Multi-turn dialogue memory based on ContextManager, supporting context clearing and history tracing.
⚡ High-Performance Inference: Supports connection to high-performance LLMs (such as DeepSeek-V3, SiliconFlow) for millisecond-level responses.

🛡️ System Robustness: Built-in exception circuit breaker mechanism to prevent infinite loops and ensure system-level errors do not pollute the conversation context.

🤖 Agent Team Configuration (agents.yaml)
This configuration file defines the roles, routing rules, and tool permissions within the multi-agent collaboration system. The system employs a pure dynamic tool injection mode, ensuring each agent loads only the specific skills it requires.

⚙️ Configuration Core Logic
Dynamic Tool Injection:
Removed hardcoded tool description lists.
Uses {tool_definitions} placeholders in system_prompt.
At runtime, the Runner automatically injects corresponding tool definitions based on the tools field.
Role Routing:
Default Agent (is_default: true): When user input fails to match specific keywords, the default agent (usually the Project Manager) performs initial analysis and distribution.
Keyword Matching (routing_keywords): The system precisely distributes tasks to corresponding sub-agents based on keywords.
Tool Permission Isolation:
Each agent possesses an independent tools list; IDs must strictly match the definitions in skill_registry.

🤖 LLM Integration Configuration (settings.xml)
Before running the agents, please ensure you configure the settings.xml file to connect to the corresponding Large Language Model service.
Configuration Instructions:
API Key: Enter your Silicon Flow API key (the current version only supports Silicon Flow for LLM access).

📜 License
This project is licensed under the Apache License 2.0.
This means you can:
Free Use: Use freely for both personal and commercial projects.
Modify: Modify the source code to meet your specific needs.
Distribute: Distribute modified versions (must include original copyright notice and change description).
Note: Apache 2.0 is a permissive license but requires retaining original copyright and license notices. Please refer to the LICENSE file for details.

🏗️ Architecture Design Highlights
Decoupled Design: Separation of adapters and core makes it easy to replace frontend interfaces (e.g., switching from console to Feishu).
Plug-and-Play Skills: Automatic discovery and loading of skills via skills/registry.py. Adding a new tool only requires writing a Python function and decorating it.
Model Agnostic: The base.py in the models/ directory defines a unified interface, allowing easy switching between different LLM providers.

🚀 Quick Start
Install Dependencies:


```bash
pip install -r requirements.txt
```


pip install -r requirements.txt
Run the Project:
```bash
python main.py
```

Start Chatting:
Once the system starts, type Hello or Open Chrome to experience agent collaboration.
📸 Runtime Log Example

The image below shows the console output during system operation, including HTTP requests, API response status, and the agent scheduling process (initial assignment is computer_butler in this scenario):：

![Runtime Log Example](images/runtime_log.png)


🤝 Contributing
Issues and Pull Requests are welcome! Whether it's fixing bugs, adding new features, or improving documentation, we warmly welcome your contributions.
Author: RayLin
Goal: To build a simple, efficient, and extensible AI agent development framework.

