from pathlib import Path

from pydantic_settings import BaseSettings

# 找到项目根目录的 .env 文件
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """应用配置，从环境变量或 .env 文件读取"""

    openai_api_key: str = ""
    openai_base_url: str | None = None
    model_name: str = "gpt-4o"  # 默认模型，可配置为 glm-4-plus 等

    # Cloudflare 五秒盾绕过开关
    cf_bypass_enabled: bool = True

    model_config = {"env_file": str(ENV_FILE), "env_file_encoding": "utf-8"}


settings = Settings()
