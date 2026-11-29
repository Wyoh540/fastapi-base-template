"""文章领域辅助函数。"""

from backend.apps.posts.constants import PostStatus


def is_editable(status: str | PostStatus) -> bool:
    """已归档的文章不可编辑。"""
    value = status.value if isinstance(status, PostStatus) else status
    return value != PostStatus.ARCHIVED.value
