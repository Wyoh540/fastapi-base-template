"""Shared Tortoise ORM bases and mixins used by every domain."""

from tortoise import Model, fields


class UUIDPrimaryKeyMixin(Model):
    """UUID v4 primary key, portable across SQLite and PostgreSQL.

    ``UUIDField(pk=True)`` auto-generates a UUID v4 on insert.
    """

    id = fields.UUIDField(primary_key=True)

    class Meta:
        abstract = True


class TimestampMixin(Model):
    """Client-managed creation / update timestamps (set by Tortoise on save)."""

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseModel(Model):
    """Base shared by every domain's ORM models.

    Tortoise derives the table name from the class name (lower-cased) unless a
    ``Meta.table`` overrides it, so every domain model pins its singular,
    snake_case table name explicitly.
    """

    class Meta:
        abstract = True
