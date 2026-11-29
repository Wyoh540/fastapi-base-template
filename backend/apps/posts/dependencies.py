"""文章领域可复用的 FastAPI 依赖。"""

import uuid
from typing import Annotated

from fastapi import Depends, Path

from backend.apps.auth.dependencies import valid_user
from backend.apps.auth.models import User
from backend.apps.posts.exceptions import NotPostOwner, PostNotFound
from backend.apps.posts.models import Post
from backend.apps.posts.service import PostService

ValidPostId = Annotated[uuid.UUID, Path(description="Post identifier")]


async def valid_post_id(post_id: ValidPostId) -> Post:
    """按 ID 加载文章，不存在则抛出 ``PostNotFound``。"""
    post = await PostService.get_post(post_id)
    if post is None:
        raise PostNotFound
    return post


async def valid_owned_post(
    post: Annotated[Post, Depends(valid_post_id)],
    current_user: Annotated[User, Depends(valid_user)],
) -> Post:
    """在 ``valid_post_id`` 之上追加作者校验；依赖按请求缓存，前者只执行一次。"""
    if post.author_id != current_user.id:
        raise NotPostOwner
    return post


OwnedPost = Annotated[Post, Depends(valid_owned_post)]
