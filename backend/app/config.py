# backend/app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)


class Settings(BaseSettings):
    # 和风天气 API
    QWEATHER_API_KEY: str = ""

    # 数据库 - 使用绝对路径
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'weather.db'}"

    # 限流配置
    RATE_LIMIT_MAX_REQUESTS: int = 950  # 留 50 次 buffer
    RATE_LIMIT_PERIOD_HOURS: int = 24

    # 管理员配置
    ADMIN_API_KEY: str = ""  # 可选，用于管理接口认证

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),  # 使用绝对路径
        env_file_encoding="utf-8"
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()