"""认证领域可复用的 FastAPI 依赖。"""

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from backend.apps.auth.constants import TokenType
from backend.apps.auth.exceptions import TokenInvalid
from backend.apps.auth.models import User
from backend.apps.auth.service import AuthService
from backend.apps.auth.utils import decode_token
from backend.config import API_PREFIX

# Swagger UI 的 Authorize 按钮会向 tokenUrl 提交凭据，必须指向本应用的登录接口。
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{API_PREFIX}/auth/login/swagger",
    auto_error=False,
    description="OAuth2 password flow — use the Authorize button in /docs.",
)

AccessToken = Annotated[str | None, Depends(oauth2_scheme)]


async def parse_jwt_data(token: AccessToken) -> dict:
    """校验 Bearer 令牌并返回其声明。"""
    if not token:
        raise TokenInvalid
    return decode_token(token, expect_type=TokenType.ACCESS)


async def valid_user(token_data: Annotated[dict, Depends(parse_jwt_data)]) -> User:
    """加载访问令牌对应的用户。"""
    subject = token_data.get("sub")
    try:
        user_id = uuid.UUID(subject)
    except (TypeError, ValueError) as exc:
        raise TokenInvalid from exc

    user = await AuthService.get_user_by_id(user_id)
    if user is None:
        raise TokenInvalid
    return user


CurrentUser = Annotated[User, Depends(valid_user)]
