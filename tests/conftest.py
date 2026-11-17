"""Shared test fixtures.

Tests run against a real SQLite database (in-memory) rather than a mocked one —
mocked sessions drift from production behaviour and hide real SQL errors.
"""

from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from httpx import ASGITransport, AsyncClient
from tortoise import Tortoise

from src.main import app

TEST_DATABASE_URL = "sqlite://:memory:"
TEST_MODULES = {"models": ["src.auth.models", "src.posts.models"]}


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """HTTP client bound to the app, with Tortoise pointed at a fresh in-memory DB.

    ``ASGITransport`` does not run the app lifespan, so the ORM is initialized
    here — the same two calls ``RegisterTortoise`` performs in production.
    """
    await Tortoise.init(db_url=TEST_DATABASE_URL, modules=TEST_MODULES)
    await Tortoise.generate_schemas()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http_client:
        yield http_client

    await Tortoise.close_connections()
    await Tortoise._reset_apps()


@pytest.fixture
def signup_user() -> Callable[[AsyncClient, str, str], Awaitable[str]]:
    """Return a helper that registers a user and hands back their access token."""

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
        return response.json()["access_token"]

    return _signup


@pytest.fixture
async def auth_client(client: AsyncClient, signup_user) -> AsyncClient:
    """Client that is already signed in as a fresh user."""
    token = await signup_user(client, "author@example.com", "author")
    client.headers["Authorization"] = f"Bearer {token}"
    return client
