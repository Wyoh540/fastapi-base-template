"""Auth domain business logic."""

import uuid

from tortoise.expressions import Q

from src.auth.config import auth_settings
from src.auth.exceptions import (
    EmailAlreadyRegistered,
    InactiveUser,
    InvalidCredentials,
    UsernameAlreadyTaken,
)
from src.auth.models import User
from src.auth.schemas import UserCreate
from src.auth.utils import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)


class AuthService:
    """Static service facade for the auth domain.

    Grouping the operations on a class (rather than loose module functions)
    gives call sites a single import point — ``AuthService`` — and keeps the
    domain's API discoverable and reusable across routers and other domains.
    """

    @staticmethod
    async def get_user_by_id(user_id: uuid.UUID) -> User | None:
        return await User.get_or_none(id=user_id)

    @staticmethod
    async def get_user_by_email(email: str) -> User | None:
        return await User.get_or_none(email=email)

    @staticmethod
    async def get_user_by_identifier(identifier: str) -> User | None:
        """Look a user up by email *or* username.

        The OAuth2 password grant calls the field ``username``; accepting both
        keeps the Swagger UI usable with whichever identifier the user remembers.
        """
        return await User.get_or_none(Q(email=identifier.lower()) | Q(username=identifier))

    @staticmethod
    async def create_user(payload: UserCreate) -> User:
        """Register a new user, rejecting duplicate email/username."""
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
        """Validate credentials and return the active user.

        ``identifier`` is the OAuth2 ``username`` field — an email address or a
        username both work.
        """
        user = await AuthService.get_user_by_identifier(identifier)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentials
        if not user.is_active:
            raise InactiveUser
        return user

    @staticmethod
    def issue_token_pair(user: User) -> tuple[str, str]:
        """Return an ``(access_token, refresh_token)`` pair for ``user``."""
        subject = str(user.id)
        claims = {"email": user.email, "username": user.username}
        return (
            create_access_token(subject, **claims),
            create_refresh_token(subject, **claims),
        )

    @staticmethod
    def access_token_ttl_seconds() -> int:
        return int(auth_settings.access_token_expire.total_seconds())
