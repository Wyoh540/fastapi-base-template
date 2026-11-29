"""认证领域的 HTTP 接口。"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Form, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from backend.apps.auth.config import auth_settings
from backend.apps.auth.constants import TokenType
from backend.apps.auth.dependencies import CurrentUser
from backend.apps.auth.exceptions import RefreshTokenRequired, TokenInvalid, UnsupportedGrantType
from backend.apps.auth.models import User
from backend.apps.auth.schemas import TokenPair, UserCreate, UserRead
from backend.apps.auth.service import AuthService
from backend.apps.auth.utils import decode_token
from backend.common.response.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE_NAME = "refresh_token"


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Creates an account and returns an access/refresh token pair.",
    responses={
        status.HTTP_409_CONFLICT: {
            "model": ResponseModel,
            "description": "Email or username already taken",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ResponseModel,
            "description": "Validation error",
        },
    },
)
async def signup(payload: UserCreate, response: Response) -> ResponseSchemaModel[TokenPair]:
    user = await AuthService.create_user(payload)
    return response_base.success(data=_token_response(user, response))


@router.post(
    "/login",
    summary="Exchange credentials for tokens",
    description=(
        "OAuth2 password grant. Submit `username` (email or username) and `password` "
        "as form data — this is the endpoint Swagger UI's Authorize button calls."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseModel,
            "description": "Invalid credentials",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ResponseModel,
            "description": "Missing form fields",
        },
    },
)
async def login(
    response: Response,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> ResponseSchemaModel[TokenPair]:
    user = await AuthService.authenticate(form_data.username, form_data.password)
    return response_base.success(data=_token_response(user, response))


@router.post(
    "/refresh",
    summary="Rotate a refresh token",
    description=(
        "OAuth2 refresh_token grant. The token is read from the `refresh_token` "
        "cookie when present, otherwise from the form body. A new access/refresh "
        "pair is issued on success."
    ),
    responses={
        status.HTTP_400_BAD_REQUEST: {
            "model": ResponseModel,
            "description": "Unsupported grant type",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseModel,
            "description": "Invalid refresh token",
        },
    },
)
async def refresh(
    response: Response,
    form_refresh_token: Annotated[str | None, Form(alias="refresh_token")] = None,
    grant_type: Annotated[str | None, Form(description="Must be 'refresh_token'")] = None,
    refresh_token: Annotated[str | None, Cookie(alias=REFRESH_COOKIE_NAME)] = None,
) -> ResponseSchemaModel[TokenPair]:
    if grant_type is not None and grant_type != "refresh_token":
        raise UnsupportedGrantType

    token = refresh_token or form_refresh_token
    if not token:
        raise RefreshTokenRequired

    claims = decode_token(token, expect_type=TokenType.REFRESH)
    user = await AuthService.get_user_by_id(_parse_subject(claims.get("sub")))
    if user is None:
        raise TokenInvalid
    return response_base.success(data=_token_response(user, response))


@router.get(
    "/me",
    summary="Return the authenticated user",
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ResponseModel,
            "description": "Not authenticated",
        },
    },
)
async def read_me(current_user: CurrentUser) -> ResponseSchemaModel[UserRead]:
    return response_base.success(data=current_user)


@router.post("/logout", summary="Clear the refresh cookie")
async def logout(response: Response) -> ResponseModel:
    response.delete_cookie(REFRESH_COOKIE_NAME)
    return response_base.success()


def _token_response(user: User, response: Response) -> dict:
    access_token, refresh_token = AuthService.issue_token_pair(user)
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=auth_settings.SECURE_COOKIES,
        samesite="lax",
        max_age=int(auth_settings.REFRESH_TOKEN_EXP.total_seconds()),
        path="/auth",
    )
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": AuthService.access_token_ttl_seconds(),
    }


def _parse_subject(subject: object) -> uuid.UUID:
    try:
        return uuid.UUID(str(subject))
    except (TypeError, ValueError) as exc:
        raise TokenInvalid from exc


@router.post(
    "/login/swagger",
    summary="Swagger UI 专用登录",
    description=(
        "供 Swagger UI 的 Authorize 按钮调用：按 RFC 6749 在响应顶层返回 token "
        "（不使用统一信封），Swagger 才能自动取出 access_token。业务方请使用 /login。"
    ),
    response_model=TokenPair,
)
async def swagger_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> dict:
    user = await AuthService.authenticate(form_data.username, form_data.password)
    access_token, refresh_token = AuthService.issue_token_pair(user)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": AuthService.access_token_ttl_seconds(),
    }
