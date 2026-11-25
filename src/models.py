"""各领域共用的 Tortoise ORM 基类与混入。"""

from tortoise import Model, fields


class UUIDPrimaryKeyMixin(Model):
    """UUID v4 主键，兼容 SQLite 与 PostgreSQL，插入时自动生成。"""

    id = fields.UUIDField(primary_key=True)

    class Meta:
        abstract = True


class TimestampMixin(Model):
    """由 Tortoise 在保存时自动维护的创建/更新时间。"""

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseModel(Model):
    """所有领域模型的基类；表名由各模型通过 ``Meta.table`` 显式指定。"""

    class Meta:
        abstract = True
