"""测试共享夹具。

使用真实的内存 SQLite，而非 mock：mock 会与生产行为产生偏差，并掩盖真实的 SQL 错误。
"""

from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from httpx import ASGITransport, AsyncClient
from tortoise import Tortoise

from backend.main import app

TEST_DATABASE_URL = "sqlite://:memory:"
TEST_MODULES = {"models": ["backend.apps.auth.models", "backend.apps.posts.models"]}


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """绑定应用的 HTTP 客户端，Tortoise 指向全新的内存数据库。

    ``ASGITransport`` 不会执行应用 lifespan，因此这里手动初始化 ORM，
    与生产环境中 ``RegisterTortoise`` 所做的两步调用一致。
    """
    await Tortoise.init(db_url=TEST_DATABASE_URL, modules=TEST_MODULES)
    await Tortoise.generate_schemas()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http_client:
        yield http_client

    await Tortoise.close_connections()
    await Tortoise._reset_apps()


@pytest.fixture
def signup_user() -> Callable[[AsyncClient, str, str], Awaitable[str]]:
    """返回一个注册用户并返回其访问令牌的辅助函数。"""

    async def _signup(client: AsyncClient, email: str, username: str) -> str:
        response = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": email,
                "username": username,
                "password": "sup3r-s3cret",
            },
        )
        assert response.status_code == 201, response.text
        return response.json()["data"]["access_token"]

    return _signup


@pytest.fixture
async def auth_client(client: AsyncClient, signup_user) -> AsyncClient:
    """已以新用户身份登录的客户端。"""
    token = await signup_user(client, "author@example.com", "author")
    client.headers["Authorization"] = f"Bearer {token}"
    return client
