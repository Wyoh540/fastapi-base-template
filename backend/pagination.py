"""通用分页组件：基于 fastapi-pagination，供各领域共用。

提供两种可选风格，默认为 Page-Based：

- Page-Based：查询参数 ``page`` / ``page_size``，响应 ``items`` / ``total`` /
  ``page`` / ``page_size`` / ``pages``
- Limit-Offset：查询参数 ``limit`` / ``offset``，响应 ``items`` / ``total`` /
  ``limit`` / ``offset``

两种风格共用同一上限约束：条数超限时限幅而不报错。
"""

from collections.abc import Sequence
from math import ceil
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from fastapi_pagination.bases import AbstractParams, BasePage, RawParams
from pydantic import BaseModel

from backend.config import settings

T = TypeVar("T")


def _resolve_size(requested: int | None) -> int:
    """按配置上限解析每页条数；省略时取 ``DEFAULT_PAGE_SIZE``，超限时限幅。"""
    return min(requested or settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE)


class PaginationParams(BaseModel, AbstractParams):
    """Page-Based 分页参数。"""

    page: int = Query(default=1, ge=1, description="1-based page number")
    page_size: int | None = Query(default=None, ge=1, description="Number of items per page")

    @property
    def size(self) -> int:
        """解析后的每页条数。"""
        return _resolve_size(self.page_size)

    @property
    def offset(self) -> int:
        """当前页需要跳过的记录数。"""
        return (self.page - 1) * self.size

    def to_raw_params(self) -> RawParams:
        return RawParams(limit=self.size, offset=self.offset)


class PaginatedResponse(BasePage[T], Generic[T]):
    """Page-Based 分页接口的统一响应结构。"""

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
        total: int,
    ) -> "PaginatedResponse[T]":
        """由已取回的单页数据与总记录数构造响应；service 层负责 SQL 侧分页。"""
        size = params.size
        return cls(
            items=items,
            total=total,
            page=params.page,
            page_size=size,
            pages=ceil(total / size) if size else 0,
        )


class LimitOffsetParams(BaseModel, AbstractParams):
    """Limit-Offset 分页参数。"""

    limit: int | None = Query(default=None, ge=1, description="Number of items per page")
    offset: int = Query(default=0, ge=0, description="Number of items to skip")

    @property
    def size(self) -> int:
        """解析后的每页条数。"""
        return _resolve_size(self.limit)

    def to_raw_params(self) -> RawParams:
        return RawParams(limit=self.size, offset=self.offset)


class LimitOffsetResponse(BasePage[T], Generic[T]):
    """Limit-Offset 分页接口的统一响应结构。"""

    limit: int
    offset: int

    __params_type__ = LimitOffsetParams

    @classmethod
    def create(
        cls,
        items: Sequence[T],
        params: LimitOffsetParams,
        *,
        total: int,
    ) -> "LimitOffsetResponse[T]":
        """由已取回的单页数据与总记录数构造响应；service 层负责 SQL 侧分页。"""
        return cls(
            items=items,
            total=total,
            limit=params.size,
            offset=params.offset,
        )


# 默认使用 Page-Based；需要 Limit-Offset 的端点改用 LimitOffsetPagination。
Pagination = Annotated[PaginationParams, Depends(PaginationParams)]
LimitOffsetPagination = Annotated[LimitOffsetParams, Depends(LimitOffsetParams)]
