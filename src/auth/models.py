"""Auth domain ORM models."""

from tortoise import fields

from src.models import BaseModel, TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, BaseModel):
    email = fields.CharField(max_length=320, unique=True, db_index=True)
    username = fields.CharField(max_length=64, unique=True, db_index=True)
    password_hash = fields.CharField(max_length=255)
    is_active = fields.BooleanField(default=True)

    class Meta:
        table = "user"
