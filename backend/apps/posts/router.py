"""文章领域的 HTTP 接口。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from backend.apps.auth.dependencies import CurrentUser
from backend.apps.posts.constants import PostStatus
from backend.apps.posts.dependencies import OwnedPost, valid_post_id
from backend.apps.posts.models import Post
from backend.apps.posts.schemas import PostCreate, PostRead, PostSummary, PostUpdate
from backend.apps.posts.service import PostService
from backend.exceptions import ErrorResponse
from backend.pagination import PaginatedResponse, Pagination, PaginationParams

router = APIRouter(prefix="/posts")

PostDep = Annotated[Post, Depends(valid_post_id)]


def _paginated_response(rows: list[Post], total: int, params: PaginationParams) -> dict:
    return {"items": rows, "total": total, "page": params.page, "page_size": params.page_size}


@router.post(
    "",
    response_model=PostRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a post",
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse, "description": "Not authenticated"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErrorResponse,
            "description": "Validation error",
        },
    },
)
async def create(payload: PostCreate, current_user: CurrentUser) -> object:
    return await PostService.create_post(current_user.id, payload)


@router.get(
    "",
    response_model=PaginatedResponse[PostSummary],
    summary="List posts",
    description="Returns one page of posts plus the total number of matching rows.",
)
async def index(
    params: Pagination,
    post_status: Annotated[PostStatus | None, Query(alias="status")] = None,
) -> dict:
    rows, total = await PostService.list_posts(params=params, status=post_status)
    return _paginated_response(rows, total, params)


@router.get(
    "/mine",
    response_model=PaginatedResponse[PostSummary],
    summary="List the authenticated user's posts",
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
async def my_posts(current_user: CurrentUser, params: Pagination) -> dict:
    rows, total = await PostService.list_posts(params=params, author_id=current_user.id)
    return _paginated_response(rows, total, params)


@router.get(
    "/{post_id}",
    response_model=PostRead,
    summary="Fetch a single post",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Post not found"},
    },
)
async def show(post: PostDep) -> object:
    return post


@router.patch(
    "/{post_id}",
    response_model=PostRead,
    summary="Update a post",
    responses={
        status.HTTP_403_FORBIDDEN: {"model": ErrorResponse, "description": "Not the author"},
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Post not found"},
        status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "Post is archived"},
    },
)
async def update(payload: PostUpdate, post: OwnedPost) -> object:
    return await PostService.update_post(post, payload)


@router.delete(
    "/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a post",
    responses={
        status.HTTP_403_FORBIDDEN: {"model": ErrorResponse, "description": "Not the author"},
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Post not found"},
    },
)
async def remove(post: OwnedPost) -> Response:
    await PostService.delete_post(post)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{post_id}/views",
    summary="Increment the view counter",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Post not found"},
    },
)
async def track_view(post: PostDep) -> dict:
    await PostService.increment_view_count(post.id)
    return {"message": "View recorded."}
