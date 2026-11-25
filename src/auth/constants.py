"""认证领域的常量与错误码。"""

from enum import StrEnum


class ErrorCode(StrEnum):
    """对外暴露的稳定机器可读错误码。"""

    INVALID_CREDENTIALS = "invalid_credentials"
    USER_INACTIVE = "user_inactive"
    EMAIL_TAKEN = "email_taken"
    USERNAME_TAKEN = "username_taken"
    TOKEN_EXPIRED = "token_expired"
    TOKEN_INVALID = "token_invalid"
    REFRESH_TOKEN_REQUIRED = "refresh_token_required"
    UNSUPPORTED_GRANT_TYPE = "unsupported_grant_type"


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"
