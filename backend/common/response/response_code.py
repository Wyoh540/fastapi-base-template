import dataclasses
from enum import Enum


class CustomCodeBase(Enum):
    """自定义状态码基类"""

    @property
    def code(self) -> int:
        """获取状态码"""
        return self.value[0]

    @property
    def msg(self) -> str:
        """获取状态码信息"""
        return self.value[1]


class CustomResponseCode(CustomCodeBase):
    """自定义响应状态码"""

    HTTP_200 = (200, "response.success")
    HTTP_400 = (400, "response.error")


@dataclasses.dataclass
class CustomResponse:
    """提供开放式响应状态码，而不是枚举，如果你想自定义响应信息，这可能很有用"""

    code: int
    msg: str
