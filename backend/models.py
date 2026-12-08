"""各领域共用的 Tortoise ORM 基类与混入。

三种主键混入（新表按实际情况三选一）：
UUID v4（对外暴露的资源 ID）、数据库自增（单库内部表）、
雪花 ID（分库分表、落库前需拿到 ID 的表）。
"""

from tortoise import Model, fields

from backend.snowflake import next_snowflake_id


class UUIDPrimaryKeyMixin(Model):
    """UUID v4 主键：无序但跨系统唯一，兼容 SQLite 与 PostgreSQL。"""

    id = fields.UUIDField(primary_key=True)

    class Meta:
        abstract = True


class AutoIncrementPrimaryKeyMixin(Model):
    """数据库自增整型主键：最省空间，适合单库写入的内部表；插入前 ``id`` 为 None。"""

    id = fields.IntField(primary_key=True)  # primary_key 时默认由数据库生成

    class Meta:
        abstract = True


class SnowflakePrimaryKeyMixin(Model):
    """64 位雪花 ID 主键：应用侧生成、大致按时间递增，实例化时即有 ``id``。

    适合分库分表或需要在落库前拿到 ID 的表；多实例须配置不同的 ``SNOWFLAKE_WORKER_ID``。
    """

    id = fields.BigIntField(primary_key=True, generated=False, default=next_snowflake_id)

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
