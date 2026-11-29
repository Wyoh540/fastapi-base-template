"""FastAPI 应用工厂、lifespan 与路由装配。"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi_pagination import add_pagination
from tortoise.contrib.fastapi import RegisterTortoise

from backend.apps import router as apps_router
from backend.apps.auth.config import auth_settings
from backend.apps.auth.service import AuthService
from backend.common.response.response_schema import (
    MsgSpecJSONResponse,
    ResponseModel,
    response_base,
)
from backend.config import API_PREFIX, settings
from backend.database import TORTOISE_ORM
from backend.exceptions import register_exception_handlers

SHOW_DOCS_IN = {"local", "dev", "development", "staging"}

_INSECURE_SECRETS = {
    "JWT_SECRET": "dev-insecure-access-secret-change-me",
    "REFRESH_TOKEN_KEY": "dev-insecure-refresh-key-change-me",
}


def _assert_secrets_configured() -> None:
    """非本地环境禁止使用占位密钥启动。"""
    if settings.is_local:
        return
    for field, placeholder in _INSECURE_SECRETS.items():
        if getattr(auth_settings, field) == placeholder:
            raise RuntimeError(
                f"AuthConfig.{field} is still the development placeholder. "
                f"Set the AUTH_{field} environment variable before deploying."
            )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """应用生命周期内保持 ORM 连接；本地按需自动建表，迁移 CLI 仍是 schema 的唯一来源。"""
    _assert_secrets_configured()
    async with RegisterTortoise(
        app,
        config=TORTOISE_ORM,
        generate_schemas=settings.is_local and settings.AUTO_CREATE_TABLES,
    ):
        await AuthService.ensure_admin()
        yield


def create_app() -> FastAPI:
    docs_enabled = settings.ENVIRONMENT.lower() in SHOW_DOCS_IN

    app = FastAPI(
        title="FastAPI Reference Application",
        version="0.1.0",
        description="Reference implementation of the fastapi-best-practices ruleset.",
        lifespan=lifespan,
        default_response_class=MsgSpecJSONResponse,
        # ``openapi_url=None`` 会同时关闭 /docs 与 /redoc。
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    if settings.CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    register_exception_handlers(app)
    add_pagination(app)

    app.include_router(apps_router, prefix=API_PREFIX)

    @app.get("/health", tags=["ops"], summary="Liveness probe")
    async def health() -> ResponseModel:
        return response_base.success(data={"status": "ok"})

    @app.get("/ready", tags=["ops"], summary="Readiness probe")
    async def ready() -> ResponseModel:
        return response_base.success(data={"status": "ready", "environment": settings.ENVIRONMENT})

    return app


app = create_app()
