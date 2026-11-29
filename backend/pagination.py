"""通用分页组件，供各领域共用。"""

from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import BaseModel, Field

from backend.config import settings

T = TypeVar("T")


class PaginationParams(BaseModel):
    """经过校验和上限约束的分页参数。"""

    page: int = Field(ge=1, description="1-based page number")
    page_size: int = Field(ge=1, description="Number of items per page")

    @property
    def offset(self) -> int:
        """当前页需要跳过的记录数。"""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """所有分页接口的统一响应结构。"""

    items: list[T]
    total: int
    page: int
    page_size: int


async def pagination_params(
    page: Annotated[int, Query(ge=1, description="1-based page number")] = 1,
    page_size: Annotated[int | None, Query(ge=1, description="Items per page")] = None,
) -> PaginationParams:
    """按配置上限解析分页参数；``page_size`` 超限时限幅而不报错。"""
    size = page_size or settings.DEFAULT_PAGE_SIZE
    return PaginationParams(page=page, page_size=min(size, settings.MAX_PAGE_SIZE))


Pagination = Annotated[PaginationParams, Depends(pagination_params)]
