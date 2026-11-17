"""Posts domain business logic.

Aggregation and shaping happen in SQL where possible; rows are hydrated into
Pydantic models only for response validation.
"""

import uuid

from tortoise.expressions import F

from src.pagination import PaginationParams
from src.posts.constants import PostStatus
from src.posts.exceptions import PostArchived
from src.posts.models import Post
from src.posts.schemas import PostCreate, PostUpdate
from src.posts.utils import is_editable


class PostService:
    """Static service facade for the posts domain.

    Grouping the operations on a class (rather than loose module functions)
    gives call sites a single import point — ``PostService`` — and keeps the
    domain's API discoverable and reusable across routers and other domains.
    """

    @staticmethod
    async def create_post(author_id: uuid.UUID, payload: PostCreate) -> Post:
        return await Post.create(
            title=payload.title,
            content=payload.content,
            status=payload.status.value,
            author_id=author_id,
        )

    @staticmethod
    async def get_post(post_id: uuid.UUID) -> Post | None:
        return await Post.get_or_none(id=post_id)

    @staticmethod
    async def list_posts(
        *,
        params: PaginationParams,
        author_id: uuid.UUID | None = None,
        status: PostStatus | None = None,
    ) -> tuple[list[Post], int]:
        """Return one page of posts plus the total row count (single query each)."""
        query = Post.all()
        if author_id is not None:
            query = query.filter(author_id=author_id)
        if status is not None:
            query = query.filter(status=status.value)

        total = await query.count()
        rows = await query.order_by("-created_at").offset(params.offset).limit(params.limit)
        return list(rows), total

    @staticmethod
    async def update_post(post: Post, payload: PostUpdate) -> Post:
        if not is_editable(post.status):
            raise PostArchived

        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        if changes:
            for field, value in changes.items():
                setattr(post, field, value.value if isinstance(value, PostStatus) else value)
            await post.save()
        return post

    @staticmethod
    async def delete_post(post: Post) -> None:
        await post.delete()

    @staticmethod
    async def increment_view_count(post_id: uuid.UUID) -> None:
        """Atomic counter bump — no read-modify-write round trip."""
        await Post.filter(id=post_id).update(view_count=F("view_count") + 1)
