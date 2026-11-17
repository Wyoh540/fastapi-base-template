"""Posts domain ORM models."""

from tortoise import fields

from src.models import BaseModel, TimestampMixin, UUIDPrimaryKeyMixin


class Post(UUIDPrimaryKeyMixin, TimestampMixin, BaseModel):
    title = fields.CharField(max_length=200, db_index=True)
    content = fields.TextField()
    author = fields.ForeignKeyField(
        "models.User", related_name="posts", on_delete=fields.OnDelete.CASCADE
    )
    status = fields.CharField(max_length=20, default="draft")
    view_count = fields.IntField(default=0)

    class Meta:
        table = "post"
