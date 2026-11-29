from uuid import uuid4

from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.migrations import operations as ops


class Migration(migrations.Migration):
    initial = True

    operations = [
        ops.CreateModel(
            name="User",
            fields=[
                (
                    "id",
                    fields.UUIDField(primary_key=True, default=uuid4, unique=True, db_index=True),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
                ("email", fields.CharField(unique=True, db_index=True, max_length=320)),
                ("username", fields.CharField(unique=True, db_index=True, max_length=64)),
                ("password_hash", fields.CharField(max_length=255)),
                ("is_active", fields.BooleanField(default=True)),
            ],
            options={"table": "user", "app": "models", "pk_attr": "id"},
            bases=["UUIDPrimaryKeyMixin", "TimestampMixin", "BaseModel"],
        ),
        ops.CreateModel(
            name="Post",
            fields=[
                (
                    "id",
                    fields.UUIDField(primary_key=True, default=uuid4, unique=True, db_index=True),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
                ("title", fields.CharField(db_index=True, max_length=200)),
                ("content", fields.TextField(unique=False)),
                (
                    "author",
                    fields.ForeignKeyField(
                        "models.User",
                        source_field="author_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="posts",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("status", fields.CharField(default="draft", max_length=20)),
                ("view_count", fields.IntField(default=0)),
            ],
            options={"table": "post", "app": "models", "pk_attr": "id"},
            bases=["UUIDPrimaryKeyMixin", "TimestampMixin", "BaseModel"],
        ),
    ]
