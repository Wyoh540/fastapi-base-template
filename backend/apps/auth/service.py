"""认证领域的业务逻辑。"""

import uuid

from tortoise.expressions import Q

from backend.apps.auth.config import auth_settings
from backend.apps.auth.exceptions import (
    EmailAlreadyRegistered,
    InactiveUser,
    InvalidCredentials,
    UsernameAlreadyTaken,
)
from backend.apps.auth.models import User
from backend.apps.auth.schemas import UserCreate
from backend.apps.auth.utils import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)


class AuthService:
    """认证领域的静态服务门面，提供统一调用入口。"""

    @staticmethod
    async def get_user_by_id(user_id: uuid.UUID) -> User | None:
        return await User.get_or_none(id=user_id)

    @staticmethod
    async def get_user_by_email(email: str) -> User | None:
        return await User.get_or_none(email=email)

    @staticmethod
    async def get_user_by_identifier(identifier: str) -> User | None:
        """按邮箱或用户名查找用户，兼容 OAuth2 的 ``username`` 字段。"""
        return await User.get_or_none(Q(email=identifier.lower()) | Q(username=identifier))

    @staticmethod
    async def create_user(payload: UserCreate) -> User:
        """注册新用户，拒绝重复的邮箱或用户名。"""
        email = payload.email.lower()
        if await AuthService.get_user_by_email(email) is not None:
            raise EmailAlreadyRegistered

        if await User.get_or_none(username=payload.username) is not None:
            raise UsernameAlreadyTaken

        return await User.create(
            email=email,
            username=payload.username,
            password_hash=hash_password(payload.password),
        )

    @staticmethod
    async def authenticate(identifier: str, password: str) -> User:
        """校验凭据并返回已激活用户；``identifier`` 可为邮箱或用户名。"""
        user = await AuthService.get_user_by_identifier(identifier)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentials
        if not user.is_active:
            raise InactiveUser
        return user

    @staticmethod
    def issue_token_pair(user: User) -> tuple[str, str]:
        """为用户签发 ``(access_token, refresh_token)`` 令牌对。"""
        subject = str(user.id)
        claims = {"email": user.email, "username": user.username}
        return (
            create_access_token(subject, **claims),
            create_refresh_token(subject, **claims),
        )

    @staticmethod
    def access_token_ttl_seconds() -> int:
        return int(auth_settings.access_token_expire.total_seconds())

    @staticmethod
    async def ensure_admin() -> User | None:
        """首次启动引导：按配置创建管理员账户（密码默认 ``admin``）。

        邮箱未配置或密码显式置空时跳过；邮箱或用户名已被占用时跳过，
        保证重复启动的幂等性，也不会劫持已有账户。
        """
        email = auth_settings.INIT_ADMIN_EMAIL
        password = auth_settings.INIT_ADMIN_PASSWORD
        if not email or not password:
            return None

        email = email.lower()
        username = auth_settings.INIT_ADMIN_USERNAME
        if await User.get_or_none(email=email) is not None:
            return None
        if await User.get_or_none(username=username) is not None:
            return None

        return await User.create(
            email=email,
            username=username,
            password_hash=hash_password(password),
        )
