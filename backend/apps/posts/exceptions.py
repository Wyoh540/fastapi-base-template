"""文章领域异常，均继承自全局 ``AppError``。"""

from backend.apps.posts.constants import ErrorCode
from backend.exceptions import AppError, ConflictError, NotFoundError, PermissionDeniedError


class PostError(AppError):
    """文章领域异常基类。"""


class PostNotFound(NotFoundError):
    code = ErrorCode.POST_NOT_FOUND
    message = "That post does not exist."


class NotPostOwner(PermissionDeniedError):
    code = ErrorCode.NOT_POST_OWNER
    message = "Only the author can modify this post."


class PostArchived(ConflictError):
    code = ErrorCode.POST_ARCHIVED
    message = "Archived posts cannot be modified."
