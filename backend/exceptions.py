"""全局异常类型及其 HTTP 表示。

所有响应（成功与失败）统一走 ``ResponseModel`` 信封 ``{code, msg, data}``；
错误信封的 ``code`` 即 HTTP 状态码，``data`` 携带可选的错误详情。
"""

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.common.response.response_schema import ResponseModel


class AppError(Exception):
    """通用应用异常基类；领域异常继承它并覆盖状态码与消息。"""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None, *, details: Any = None) -> None:
        self.message = message or self.message
        self.details = details
        super().__init__(self.message)

    def to_payload(self) -> dict[str, Any]:
        """错误响应统一信封；``code`` 与 HTTP 状态码一致。"""
        return ResponseModel(
            code=self.status_code, msg=self.message, data=self.details
        ).model_dump()


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    message = "The requested resource was not found."


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    message = "The request conflicts with the current state of the resource."


class AuthenticationError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    message = "Authentication failed."


class PermissionDeniedError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    message = "You do not have permission to perform this action."


def register_exception_handlers(app: FastAPI) -> None:
    """统一注册异常处理器，让客户端始终收到同一种错误响应信封。"""

    @app.exception_handler(AppError)
    async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_payload())

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        """把 FastAPI 的 422 错误也转成统一响应信封。"""
        payload = ResponseModel(
            code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            msg="Request validation failed.",
            data=jsonable_encoder(exc.errors()),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=payload.model_dump(),
        )
