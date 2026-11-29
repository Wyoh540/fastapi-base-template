"""全局配置：运行环境、数据库与 CORS；领域配置放在各自目录。"""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

API_PREFIX = "/api/v1"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # -- 应用 ------------------------------------------------------------
    ENVIRONMENT: str = "local"
    DEBUG: bool = False

    # -- 数据库 ----------------------------------------------------------
    # Tortoise URL 格式：sqlite://<path>、postgres://user:pass@host:port/db
    DATABASE_URL: str = "sqlite://./app.db"
    # 默认关闭：schema 以迁移 CLI 为唯一来源；本地开启自动建表会让下次迁移报“表已存在”。
    AUTO_CREATE_TABLES: bool = False

    # -- 分页 ------------------------------------------------------------
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # -- 跨域 ------------------------------------------------------------
    CORS_ORIGINS: list[str] = Field(default_factory=list)

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """兼容逗号分隔的环境变量字符串。"""
        if isinstance(value, str) and not value.strip().startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_local(self) -> bool:
        return self.ENVIRONMENT.lower() in {"local", "dev", "development"}


@lru_cache
def get_settings() -> Settings:
    """缓存的配置单例，``lru_cache`` 保证环境变量只读取一次。"""
    return Settings()


settings = get_settings()
