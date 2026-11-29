"""通用分页模块测试。"""

from httpx import AsyncClient

from backend.config import settings
from backend.pagination import (
    LimitOffsetParams,
    LimitOffsetResponse,
    PaginatedResponse,
    PaginationParams,
)


async def test_defaults_are_applied_when_page_size_is_omitted() -> None:
    params = PaginationParams(page=1, page_size=None)

    assert params.page == 1
    assert params.size == settings.DEFAULT_PAGE_SIZE


async def test_page_size_is_clamped_to_the_configured_maximum(
    monkeypatch,
) -> None:
    monkeypatch.setattr(settings, "MAX_PAGE_SIZE", 50)

    params = PaginationParams(page=1, page_size=5000)

    assert params.size == 50


async def test_offset_and_limit_derive_from_the_window() -> None:
    params = PaginationParams(page=3, page_size=25)

    assert params.offset == 50
    assert params.size == 25


async def test_page_response_is_built_from_pre_paginated_rows() -> None:
    params = PaginationParams(page=2, page_size=2)
    page = PaginatedResponse.create(["a", "b"], params, total=3)

    assert page.items == ["a", "b"]
    assert page.total == 3
    assert page.page == 2
    assert page.page_size == 2
    assert page.pages == 2


async def test_limit_offset_defaults_apply_when_limit_is_omitted() -> None:
    params = LimitOffsetParams()

    assert params.size == settings.DEFAULT_PAGE_SIZE
    assert params.offset == 0


async def test_limit_offset_size_is_clamped_to_the_configured_maximum(monkeypatch) -> None:
    monkeypatch.setattr(settings, "MAX_PAGE_SIZE", 50)

    params = LimitOffsetParams(limit=5000)

    assert params.size == 50
    raw = params.to_raw_params()
    assert raw.limit == 50
    assert raw.offset == 0


async def test_limit_offset_response_is_built_from_pre_paginated_rows() -> None:
    params = LimitOffsetParams(limit=2, offset=2)
    page = LimitOffsetResponse.create(["c", "d"], params, total=5)

    assert page.items == ["c", "d"]
    assert page.total == 5
    assert page.limit == 2
    assert page.offset == 2


async def test_endpoint_clamps_an_oversized_page_size(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/v1/posts", params={"page_size": 9999})

    assert response.status_code == 200
    assert response.json()["data"]["page_size"] == settings.MAX_PAGE_SIZE


async def test_endpoint_rejects_a_non_positive_page(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/v1/posts", params={"page": 0})

    assert response.status_code == 422
    assert response.json()["code"] == 422


async def test_second_page_returns_the_remaining_rows(auth_client: AsyncClient) -> None:
    for index in range(3):
        await auth_client.post("/api/v1/posts", json={"title": f"Post {index}", "content": "body"})

    first = await auth_client.get("/api/v1/posts", params={"page": 1, "page_size": 2})
    second = await auth_client.get("/api/v1/posts", params={"page": 2, "page_size": 2})

    assert first.json()["data"]["total"] == 3
    assert len(first.json()["data"]["items"]) == 2
    assert len(second.json()["data"]["items"]) == 1
    assert second.json()["data"]["page"] == 2
