from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    DASHSCOPE_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    OPENAI_API_BASE: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_DB: str = "student_agent"
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = ""

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    LOG_LEVEL: str = "INFO"
    TRACE_ENABLED: bool = True

    MAX_TOKENS: int = 2000
    MODEL_NAME: str = "qwen-max"

    JOB_PARSING_TIMEOUT: int = 60
    EVALUATION_TIMEOUT: int = 120
    FEEDBACK_TIMEOUT: int = 60

    REDIS_CACHE_TTL: int = 3600
    MAX_RETRIES: int = 3

    LOG_DIR: str = "data/logs"
    MONITOR_DIR: str = "data/monitor"
    EVALUATION_DIR: str = "data/evaluation"


settings = Settings()
