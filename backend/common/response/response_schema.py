from typing import Any, Generic, TypeVar, overload

from fastapi.encoders import decimal_encoder
from msgspec import json
from pydantic import BaseModel, Field
from starlette.responses import JSONResponse

from backend.common.response.response_code import CustomResponse, CustomResponseCode

SchemaT = TypeVar("SchemaT")

# 复用编码器实例，并按 FastAPI 默认行为将 Decimal 编码为数字，避免与常规响应路径产生差异
_msg_spec_encoder: json.Encoder = json.Encoder(decimal_format=decimal_encoder)


class MsgSpecJSONResponse(JSONResponse):
    """使用高性能的 msgspec 库将数据序列化为 JSON 的响应类。"""

    def render(self, content: Any) -> bytes:
        return _msg_spec_encoder.encode(content)


class ResponseModel(BaseModel):
    """统一返回信封：``{"code": 200, "msg": "...", "data": ...}``。

    示例::

        @router.get('/test')
        def test() -> ResponseModel:
            return ResponseModel(data={'test': 'test'})
    """

    code: int = Field(CustomResponseCode.HTTP_200.code, description="返回状态码")
    msg: str = Field(CustomResponseCode.HTTP_200.msg, description="返回信息")
    data: Any | None = Field(None, description="返回数据")


class ResponseSchemaModel(ResponseModel, Generic[SchemaT]):
    """``data`` 带固定 schema 的统一返回模型。

    示例::

        @router.get('/test')
        def test() -> ResponseSchemaModel[GetApiDetail]:
            return ResponseSchemaModel[GetApiDetail](data=GetApiDetail(...))
    """

    data: SchemaT


class ResponseBase:
    """统一返回方法"""

    @staticmethod
    def _response(
        *,
        res: CustomResponseCode | CustomResponse,
        data: Any | None,
    ) -> ResponseModel | ResponseSchemaModel[Any]:
        """请求返回通用方法；``data`` 为空时省去 schema 包装。"""
        if data is None:
            return ResponseModel(code=res.code, msg=res.msg, data=data)
        return ResponseSchemaModel[Any](code=res.code, msg=res.msg, data=data)

    @overload
    def success(
        self,
        *,
        res: CustomResponseCode | CustomResponse = CustomResponseCode.HTTP_200,
        data: None = None,
    ) -> ResponseModel: ...

    @overload
    def success(
        self,
        *,
        res: CustomResponseCode | CustomResponse = CustomResponseCode.HTTP_200,
        data: SchemaT,
    ) -> ResponseSchemaModel[SchemaT]: ...

    def success(
        self,
        *,
        res: CustomResponseCode | CustomResponse = CustomResponseCode.HTTP_200,
        data: Any | None = None,
    ) -> ResponseModel | ResponseSchemaModel[Any]:
        """成功响应。"""
        return self._response(res=res, data=data)

    @overload
    def fail(
        self,
        *,
        res: CustomResponseCode | CustomResponse = CustomResponseCode.HTTP_400,
        data: None = None,
    ) -> ResponseModel: ...

    @overload
    def fail(
        self,
        *,
        res: CustomResponseCode | CustomResponse = CustomResponseCode.HTTP_400,
        data: SchemaT,
    ) -> ResponseSchemaModel[SchemaT]: ...

    def fail(
        self,
        *,
        res: CustomResponseCode | CustomResponse = CustomResponseCode.HTTP_400,
        data: Any = None,
    ) -> ResponseModel | ResponseSchemaModel[Any]:
        """失败响应。"""
        return self._response(res=res, data=data)


response_base: ResponseBase = ResponseBase()
