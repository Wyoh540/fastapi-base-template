"""通用分页组件：基于 fastapi-pagination，供各领域共用。

保留本项目的 API 契约：查询参数 ``page`` / ``page_size``，响应信封
``items`` / ``total`` / ``page`` / ``page_size``，``page_size`` 超限时限幅而不报错。
"""

from collections.abc import Sequence
from math import ceil
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from fastapi_pagination.bases import AbstractParams, BasePage, RawParams
from pydantic import BaseModel

from backend.config import settings

T = TypeVar("T")


class PaginationParams(BaseModel, AbstractParams):
    """经过校验和上限约束的分页参数。"""

    page: int = Query(default=1, ge=1, description="1-based page number")
    page_size: int | None = Query(default=None, ge=1, description="Number of items per page")

    @property
    def size(self) -> int:
        """解析后的每页条数；``page_size`` 省略时取 ``DEFAULT_PAGE_SIZE``。"""
        return min(self.page_size or settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE)

    @property
    def offset(self) -> int:
        """当前页需要跳过的记录数。"""
        return (self.page - 1) * self.size

    @property
    def limit(self) -> int:
        return self.size

    def to_raw_params(self) -> RawParams:
        return RawParams(limit=self.limit, offset=self.offset)


class PaginatedResponse(BasePage[T], Generic[T]):
    """所有分页接口的统一响应结构。"""

    page: int
    page_size: int
    pages: int

    __params_type__ = PaginationParams

    @classmethod
    def create(
        cls,
        items: Sequence[T],
        params: PaginationParams,
        *,
        total: int | None = None,
        **kwargs: object,
    ) -> "PaginatedResponse[T]":
        """由已取回的单页数据与总记录数构造响应；service 层负责 SQL 侧分页。"""
        size = params.limit
        resolved_total = total if total is not None else len(items)
        return cls(
            items=items,
            total=resolved_total,
            page=params.page,
            page_size=size,
            pages=ceil(resolved_total / size) if size else 0,
        )


Pagination = Annotated[PaginationParams, Depends(PaginationParams)]
