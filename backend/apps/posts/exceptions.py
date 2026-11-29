"""文章领域异常，均继承自全局 ``AppError``。"""

from backend.exceptions import AppError, ConflictError, NotFoundError, PermissionDeniedError


class PostError(AppError):
    """文章领域异常基类。"""


class PostNotFound(NotFoundError):
    message = "That post does not exist."


class NotPostOwner(PermissionDeniedError):
    message = "Only the author can modify this post."


class PostArchived(ConflictError):
    message = "Archived posts cannot be modified."
