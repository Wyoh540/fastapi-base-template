"""Tortoise ORM configuration.

``TORTOISE_ORM`` is the single source of truth for the schema — both the
FastAPI lifespan (``RegisterTortoise``) and the ``tortoise`` migration CLI
read it.
"""

from tortoise.config import AppConfig, DBUrlConfig, TortoiseConfig

from src.config import settings

TORTOISE_ORM = TortoiseConfig(
    connections={"default": DBUrlConfig(url=settings.DATABASE_URL)},
    apps={
        "models": AppConfig(
            models=[
                "src.auth.models",
                "src.posts.models",
            ],
            default_connection="default",
            migrations="migrations",
        )
    },
    use_tz=True,
    timezone="UTC",
)
