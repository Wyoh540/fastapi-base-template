"""认证领域配置（环境变量前缀 ``AUTH_``）。"""

from datetime import timedelta

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# RFC 7518 §3.2：HMAC-SHA256 密钥至少 256 位（32 字节）。
MIN_SECRET_BYTES = 32

# 管理员引导的默认口令；生产环境应通过 AUTH_INIT_ADMIN_PASSWORD 覆盖。
DEFAULT_ADMIN_PASSWORD = "admin"

# 开发占位密钥：非本地环境启动时命中即拒绝（占位值与字段默认值保持同源）。
_DEV_ACCESS_SECRET = "dev-insecure-access-secret-change-me"
_DEV_REFRESH_SECRET = "dev-insecure-refresh-key-change-me"


class AuthConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AUTH_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    JWT_ALG: str = "HS256"
    JWT_SECRET: str = _DEV_ACCESS_SECRET
    JWT_EXP_MINUTES: int = 5

    REFRESH_TOKEN_KEY: str = _DEV_REFRESH_SECRET
    REFRESH_TOKEN_EXP: timedelta = timedelta(days=30)

    SECURE_COOKIES: bool = True

    # -- 首次启动管理员引导 ---------------------------------------------
    # 邮箱缺失或密码显式置空即跳过引导；账户已存在时跳过（幂等）。
    # 默认口令仅为开箱即用，生产环境务必通过 AUTH_INIT_ADMIN_PASSWORD 覆盖。
    INIT_ADMIN_EMAIL: str | None = None
    INIT_ADMIN_USERNAME: str = "admin"
    INIT_ADMIN_PASSWORD: str | None = DEFAULT_ADMIN_PASSWORD

    @field_validator("JWT_SECRET", "REFRESH_TOKEN_KEY")
    @classmethod
    def _secret_min_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) < MIN_SECRET_BYTES:
            raise ValueError(
                f"HMAC secrets must be at least {MIN_SECRET_BYTES} bytes long "
                "(RFC 7518 section 3.2)."
            )
        return value

    @field_validator("INIT_ADMIN_PASSWORD")
    @classmethod
    def _admin_password_strength(cls, value: str | None) -> str | None:
        # 空字符串视为未配置（容器编排变量透传的默认值）；仅默认口令豁免长度要求。
        if value and len(value) < 8 and value != DEFAULT_ADMIN_PASSWORD:
            raise ValueError("INIT_ADMIN_PASSWORD must be at least 8 characters long.")
        return value

    def insecure_secret_fields(self) -> list[str]:
        """返回仍在使用开发占位值的密钥字段名，供非本地环境的启动检查。"""
        placeholders = {"JWT_SECRET": _DEV_ACCESS_SECRET, "REFRESH_TOKEN_KEY": _DEV_REFRESH_SECRET}
        return [
            field
            for field, placeholder in placeholders.items()
            if getattr(self, field) == placeholder
        ]

    @property
    def access_token_expire(self) -> timedelta:
        return timedelta(minutes=self.JWT_EXP_MINUTES)


auth_settings = AuthConfig()
