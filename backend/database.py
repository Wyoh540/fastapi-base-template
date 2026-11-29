"""Tortoise ORM 配置：应用 lifespan 与迁移 CLI 共用 ``TORTOISE_ORM`` 这一唯一来源。"""

from tortoise.config import AppConfig, DBUrlConfig, TortoiseConfig

from backend.config import settings

TORTOISE_ORM = TortoiseConfig(
    connections={"default": DBUrlConfig(url=settings.DATABASE_URL)},
    apps={
        "models": AppConfig(
            models=[
                "backend.apps.auth.models",
                "backend.apps.posts.models",
            ],
            default_connection="default",
            migrations="backend.migrations",
        )
    },
    use_tz=True,
    timezone="UTC",
)
