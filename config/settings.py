import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # 模型配置
    PRIMARY_MODEL: str = os.getenv("PRIMARY_MODEL", "deepseek-ai/DeepSeek-V3")
    FALLBACK_MODEL: str = os.getenv("FALLBACK_MODEL", "Qwen-2.5-72B")

    # API Keys
    SILICON_API_KEY: str = os.getenv("SILICON_API_KEY", "************")

    # 系统配置
    MAX_LOOP_COUNT: int = 20
    MEMORY_FILE_PATH: str = "data/memory.jsonl"

    # 渠道配置
    DEFAULT_CHANNEL: str = "console"


settings = Settings()