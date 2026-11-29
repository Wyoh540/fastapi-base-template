"""认证领域测试。"""

from httpx import AsyncClient

from backend.apps.auth.config import auth_settings
from backend.apps.auth.models import User
from backend.apps.auth.service import AuthService
from backend.apps.auth.utils import verify_password

SIGNUP_PAYLOAD = {
    "email": "alice@example.com",
    "username": "alice",
    "password": "sup3r-s3cret",
}


async def test_signup_creates_user_and_returns_tokens(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    assert response.status_code == 201
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "response.success"
    data = body["data"]
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["expires_in"] == 300


async def test_signup_rejects_duplicate_email(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    response = await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    assert response.status_code == 409
    assert response.json()["code"] == 409
    assert response.json()["data"] is None


async def test_signup_rejects_weak_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/signup", json={**SIGNUP_PAYLOAD, "password": "short"}
    )

    assert response.status_code == 422
    assert response.json()["code"] == 422
    assert response.json()["data"]


async def test_login_with_valid_credentials(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    response = await client.post(
        "/api/v1/auth/login",
        data={"username": SIGNUP_PAYLOAD["email"], "password": SIGNUP_PAYLOAD["password"]},
    )

    assert response.status_code == 200
    assert response.json()["data"]["access_token"]


async def test_login_accepts_a_username_instead_of_an_email(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    response = await client.post(
        "/api/v1/auth/login",
        data={"username": SIGNUP_PAYLOAD["username"], "password": SIGNUP_PAYLOAD["password"]},
    )

    assert response.status_code == 200
    assert response.json()["data"]["access_token"]


async def test_login_with_wrong_password(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    response = await client.post(
        "/api/v1/auth/login",
        data={"username": SIGNUP_PAYLOAD["email"], "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == 401


async def test_login_requires_form_fields(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/login", data={"username": "alice"})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == 422
    assert body["data"]


async def test_me_requires_a_token(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401


async def test_me_returns_the_authenticated_user(client: AsyncClient) -> None:
    signup = await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)
    token = signup.json()["data"]["access_token"]

    response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["email"] == SIGNUP_PAYLOAD["email"]
    assert body["username"] == SIGNUP_PAYLOAD["username"]
    assert "password_hash" not in body


async def test_refresh_rotates_the_token_pair(client: AsyncClient) -> None:
    signup = await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)
    refresh_token = signup.json()["data"]["refresh_token"]

    response = await client.post("/api/v1/auth/refresh", data={"refresh_token": refresh_token})

    assert response.status_code == 200
    assert response.json()["data"]["access_token"]


async def test_refresh_reads_the_cookie(client: AsyncClient) -> None:
    signup = await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)
    refresh_token = signup.json()["data"]["refresh_token"]
    client.cookies.set("refresh_token", refresh_token)

    response = await client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    assert response.json()["data"]["access_token"]


async def test_refresh_rejects_an_access_token(client: AsyncClient) -> None:
    signup = await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)
    access_token = signup.json()["data"]["access_token"]

    response = await client.post("/api/v1/auth/refresh", data={"refresh_token": access_token})

    assert response.status_code == 401
    assert response.json()["code"] == 401


async def test_refresh_requires_a_token(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/refresh", data={})

    assert response.status_code == 401
    assert response.json()["code"] == 401


async def test_admin_bootstrap_skips_when_unconfigured(client: AsyncClient) -> None:
    assert await AuthService.ensure_admin() is None
    assert await User.all().count() == 0


async def test_admin_bootstrap_uses_the_default_password(client: AsyncClient, monkeypatch) -> None:
    """仅配置邮箱时，使用默认口令 ``admin`` 创建管理员。"""
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_EMAIL", "root@example.com")

    admin = await AuthService.ensure_admin()

    assert admin is not None
    assert admin.username == "admin"
    assert verify_password("admin", admin.password_hash)


async def test_admin_bootstrap_creates_the_configured_account(
    client: AsyncClient, monkeypatch
) -> None:
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_EMAIL", "root@example.com")
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_USERNAME", "root")
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_PASSWORD", "sup3r-s3cret")

    admin = await AuthService.ensure_admin()

    assert admin is not None
    assert admin.email == "root@example.com"
    assert admin.username == "root"
    assert verify_password("sup3r-s3cret", admin.password_hash)


async def test_admin_bootstrap_is_idempotent(client: AsyncClient, monkeypatch) -> None:
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_EMAIL", "root@example.com")
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_USERNAME", "root")
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_PASSWORD", "sup3r-s3cret")

    first = await AuthService.ensure_admin()
    second = await AuthService.ensure_admin()

    assert first is not None
    assert second is None  # 已存在时跳过，不重复创建
    assert await User.all().count() == 1


async def test_admin_bootstrap_does_not_hijack_existing_accounts(
    client: AsyncClient, monkeypatch
) -> None:
    await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    monkeypatch.setattr(auth_settings, "INIT_ADMIN_EMAIL", SIGNUP_PAYLOAD["email"])
    monkeypatch.setattr(auth_settings, "INIT_ADMIN_PASSWORD", "another-passw0rd")

    assert await AuthService.ensure_admin() is None
    assert await User.all().count() == 1


async def test_swagger_token_returns_top_level_oauth2_shape(client: AsyncClient) -> None:
    """Swagger 专用端点按 RFC 6749 在顶层返回 token，供 Authorize 按钮自动取出。"""
    await client.post("/api/v1/auth/signup", json=SIGNUP_PAYLOAD)

    response = await client.post(
        "/api/v1/auth/login/swagger",
        data={"username": SIGNUP_PAYLOAD["email"], "password": SIGNUP_PAYLOAD["password"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert "data" not in body  # 不包信封
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    me = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"}
    )
    assert me.status_code == 200
