"""文章领域的 HTTP 接口。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi_pagination import create_page

from backend.apps.auth.dependencies import CurrentUser
from backend.apps.posts.constants import PostStatus
from backend.apps.posts.dependencies import OwnedPost, ValidPostId, valid_post_id
from backend.apps.posts.exceptions import PostNotFound
from backend.apps.posts.models import Post
from backend.apps.posts.schemas import PostCreate, PostRead, PostSummary, PostUpdate
from backend.apps.posts.service import PostService
from backend.common.response.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.pagination import PaginatedResponse, Pagination

router = APIRouter(prefix="/posts")

PostDep = Annotated[Post, Depends(valid_post_id)]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a post",
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ResponseModel, "description": "Not authenticated"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ResponseModel,
            "description": "Validation error",
        },
    },
)
async def create(payload: PostCreate, current_user: CurrentUser) -> ResponseSchemaModel[PostRead]:
    post = await PostService.create_post(current_user.id, payload)
    return response_base.success(data=post)


@router.get(
    "",
    summary="List posts",
    description="Returns one page of posts plus the total number of matching rows.",
)
async def index(
    params: Pagination,
    post_status: Annotated[PostStatus | None, Query(alias="status")] = None,
) -> ResponseSchemaModel[PaginatedResponse[PostSummary]]:
    rows, total = await PostService.list_posts(params=params, status=post_status)
    return response_base.success(data=create_page(rows, total=total, params=params))


@router.get(
    "/mine",
    summary="List the authenticated user's posts",
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ResponseModel, "description": "Not authenticated"},
    },
)
async def my_posts(
    current_user: CurrentUser, params: Pagination
) -> ResponseSchemaModel[PaginatedResponse[PostSummary]]:
    rows, total = await PostService.list_posts(params=params, author_id=current_user.id)
    return response_base.success(data=create_page(rows, total=total, params=params))


@router.get(
    "/{post_id}",
    summary="Fetch a single post",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ResponseModel, "description": "Post not found"},
    },
)
async def show(post: PostDep) -> ResponseSchemaModel[PostRead]:
    return response_base.success(data=post)


@router.patch(
    "/{post_id}",
    summary="Update a post",
    responses={
        status.HTTP_403_FORBIDDEN: {"model": ResponseModel, "description": "Not the author"},
        status.HTTP_404_NOT_FOUND: {"model": ResponseModel, "description": "Post not found"},
        status.HTTP_409_CONFLICT: {"model": ResponseModel, "description": "Post is archived"},
    },
)
async def update(payload: PostUpdate, post: OwnedPost) -> ResponseSchemaModel[PostRead]:
    return response_base.success(data=await PostService.update_post(post, payload))


@router.delete(
    "/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a post",
    responses={
        status.HTTP_403_FORBIDDEN: {"model": ResponseModel, "description": "Not the author"},
        status.HTTP_404_NOT_FOUND: {"model": ResponseModel, "description": "Post not found"},
    },
)
async def remove(post: OwnedPost) -> Response:
    await PostService.delete_post(post)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{post_id}/views",
    summary="Increment the view counter",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ResponseModel, "description": "Post not found"},
    },
)
async def track_view(post_id: ValidPostId) -> ResponseModel:
    if not await PostService.increment_view_count(post_id):
        raise PostNotFound
    return response_base.success(data={"message": "View recorded."})
