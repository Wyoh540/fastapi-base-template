"""认证领域异常，均继承自全局 ``AppError``。"""

from fastapi import status

from backend.exceptions import AppError, AuthenticationError, ConflictError


class AuthError(AuthenticationError):
    """认证失败异常基类。"""


class InvalidCredentials(AuthError):
    message = "Invalid email or password."


class InactiveUser(AuthError):
    message = "This account is deactivated."


class TokenExpired(AuthError):
    message = "The token has expired."


class TokenInvalid(AuthError):
    message = "The token is invalid."


class RefreshTokenRequired(AuthError):
    message = "A refresh token is required for this operation."


class UnsupportedGrantType(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    message = "The grant_type must be 'refresh_token'."


class EmailAlreadyRegistered(ConflictError):
    message = "That email address is already registered."


class UsernameAlreadyTaken(ConflictError):
    message = "That username is already taken."
