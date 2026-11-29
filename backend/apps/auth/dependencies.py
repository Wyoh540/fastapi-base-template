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

# Swagger UI 的 Authorize 按钮会向 tokenUrl 提交凭据；/login/swagger 是 Swagger
# 专用的 OAuth2 端点（顶层返回 token，信封格式会让 Swagger 取不到 access_token）。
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


async def user_from_claims(claims: dict) -> User:
    """从令牌声明解析出用户；声明无效或用户不存在时抛 ``TokenInvalid``。"""
    subject = claims.get("sub")
    try:
        user_id = uuid.UUID(subject)
    except (TypeError, ValueError) as exc:
        raise TokenInvalid from exc

    user = await AuthService.get_user_by_id(user_id)
    if user is None:
        raise TokenInvalid
    return user


async def valid_user(token_data: Annotated[dict, Depends(parse_jwt_data)]) -> User:
    """加载访问令牌对应的用户。"""
    return await user_from_claims(token_data)


CurrentUser = Annotated[User, Depends(valid_user)]
