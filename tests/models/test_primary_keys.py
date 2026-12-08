"""共享 ORM 基类（主键混入）的行为测试。"""

import sys

import pytest
from tortoise import Tortoise

from backend.models import (
    AutoIncrementPrimaryKeyMixin,
    BaseModel,
    SnowflakePrimaryKeyMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from backend.snowflake import SnowflakeGenerator, SnowflakeIdError


class UuidRow(UUIDPrimaryKeyMixin, TimestampMixin, BaseModel):
    class Meta:
        table = "pk_test_uuid_row"


class AutoIncRow(AutoIncrementPrimaryKeyMixin, TimestampMixin, BaseModel):
    class Meta:
        table = "pk_test_auto_inc_row"


class SnowflakeRow(SnowflakePrimaryKeyMixin, TimestampMixin, BaseModel):
    class Meta:
        table = "pk_test_snowflake_row"


@pytest.fixture
async def orm():
    """独立内存库注册测试模型；不走 lifespan，需手动初始化 ORM。"""
    await Tortoise.init(
        db_url="sqlite://:memory:", modules={"test_models": [sys.modules[__name__]]}
    )
    await Tortoise.generate_schemas()
    yield
    await Tortoise.close_connections()
    await Tortoise._reset_apps()


async def test_uuid_pk_is_generated_on_insert(orm) -> None:
    row = await UuidRow.create()

    assert row.id is not None


async def test_autoincrement_pk_is_assigned_by_the_database(orm) -> None:
    assert (await AutoIncRow.create()).id == 1
    assert (await AutoIncRow.create()).id == 2


async def test_snowflake_pk_is_available_before_insert(orm) -> None:
    """雪花 ID 在实例化时即生成：落库前就能拿到 ID 回填关联、批量插入。"""
    row = SnowflakeRow()

    assert row.id is not None

    await row.save()
    assert await SnowflakeRow.filter(id=row.id).exists()


def test_snowflake_ids_are_unique_increasing_and_carry_worker_id() -> None:
    generator = SnowflakeGenerator(worker_id=7)
    ids = [generator.next_id() for _ in range(1_000)]

    assert ids == sorted(ids)
    assert len(set(ids)) == len(ids)
    assert ((ids[0] >> 12) & 0x3FF) == 7


def test_snowflake_rejects_clock_rollback() -> None:
    generator = SnowflakeGenerator()
    generator._last_ms = SnowflakeGenerator._now_ms() + 10_000  # 模拟时钟回拨

    with pytest.raises(SnowflakeIdError, match="时钟回拨"):
        generator.next_id()
