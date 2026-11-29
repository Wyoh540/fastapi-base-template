"""密码哈希与 JWT 工具。"""

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from backend.apps.auth.config import auth_settings
from backend.apps.auth.constants import TokenType
from backend.apps.auth.exceptions import TokenExpired, TokenInvalid

# bcrypt 只读取前 72 字节；先用 SHA-256 预哈希成固定 32 字节，
# 避免长口令被截断后与另一个口令等价。


def _prepare(password: str) -> bytes:
    return hashlib.sha256(password.encode("utf-8")).digest()


def hash_password(password: str) -> str:
    """返回密码的 bcrypt 哈希（ASCII 字符串）。"""
    return bcrypt.hashpw(_prepare(password), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    """以常数时间比较密码与已存储的 bcrypt 哈希。"""
    try:
        return bcrypt.checkpw(_prepare(password), password_hash.encode("ascii"))
    except (ValueError, TypeError):
        # 哈希格式损坏时按登录失败处理，不返回 500。
        return False


def _build_token(
    subject: str,
    token_type: TokenType,
    secret: str,
    expires_in: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type.value,
        "iat": now,
        "exp": now + expires_in,
        **(extra_claims or {}),
    }
    return jwt.encode(payload, secret, algorithm=auth_settings.JWT_ALG)


def create_access_token(subject: str, **extra_claims: Any) -> str:
    return _build_token(
        subject=subject,
        token_type=TokenType.ACCESS,
        secret=auth_settings.JWT_SECRET,
        expires_in=auth_settings.access_token_expire,
        extra_claims=extra_claims,
    )


def create_refresh_token(subject: str, **extra_claims: Any) -> str:
    return _build_token(
        subject=subject,
        token_type=TokenType.REFRESH,
        secret=auth_settings.REFRESH_TOKEN_KEY,
        expires_in=auth_settings.REFRESH_TOKEN_EXP,
        extra_claims=extra_claims,
    )


def decode_token(token: str, *, expect_type: TokenType) -> dict[str, Any]:
    """解码并校验令牌，失败时抛出对应的领域异常。"""
    secret = (
        auth_settings.JWT_SECRET
        if expect_type is TokenType.ACCESS
        else auth_settings.REFRESH_TOKEN_KEY
    )
    try:
        payload = jwt.decode(token, secret, algorithms=[auth_settings.JWT_ALG])
    except ExpiredSignatureError as exc:
        raise TokenExpired from exc
    except InvalidTokenError as exc:
        raise TokenInvalid from exc

    if payload.get("type") != expect_type.value:
        raise TokenInvalid
    return payload
