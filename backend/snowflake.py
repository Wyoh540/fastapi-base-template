"""雪花 ID 发号器：64 位 = 1 符号位 + 41 位毫秒时间戳 + 10 位机器码 + 12 位序列号。

纪元起点一经上线不可更改；多实例部署时必须为每个实例配置互不相同的
``SNOWFLAKE_WORKER_ID``，否则会产生重复 ID。
"""

import threading
import time

from backend.config import settings

# 自定义纪元：2024-01-01T00:00:00Z（毫秒）。
EPOCH_MS = 1_704_067_200_000

MAX_WORKER_ID = (1 << 10) - 1  # 1023
_SEQUENCE_MASK = (1 << 12) - 1  # 每毫秒 4096 个号


class SnowflakeIdError(RuntimeError):
    """时钟回拨导致无法安全发号。"""


class SnowflakeGenerator:
    """线程安全的雪花 ID 生成器，同一进程共用一个实例即可。"""

    def __init__(self, worker_id: int = 0, epoch_ms: int = EPOCH_MS) -> None:
        if not 0 <= worker_id <= MAX_WORKER_ID:
            raise ValueError(f"worker_id 必须在 0..{MAX_WORKER_ID} 之间，当前为 {worker_id}")
        self._worker_id = worker_id
        self._epoch_ms = epoch_ms
        self._last_ms = -1
        self._sequence = 0
        self._lock = threading.Lock()

    def next_id(self) -> int:
        """生成下一个全局唯一、大致按时间递增的 64 位 ID。"""
        with self._lock:
            now_ms = self._now_ms()
            if now_ms < self._last_ms:
                raise SnowflakeIdError(f"系统时钟回拨 {self._last_ms - now_ms} ms，拒绝发号")
            if now_ms == self._last_ms:
                self._sequence = (self._sequence + 1) & _SEQUENCE_MASK
                if self._sequence == 0:  # 当前毫秒的号已耗尽，自旋到下一毫秒
                    while (now_ms := self._now_ms()) <= self._last_ms:
                        pass
            else:
                self._sequence = 0
            self._last_ms = now_ms
            return (
                (now_ms - self._epoch_ms) << 22
                | self._worker_id << 12
                | self._sequence
            )

    @staticmethod
    def _now_ms() -> int:
        return time.time_ns() // 1_000_000


# 进程级单例：worker_id 来自全局配置（环境变量 SNOWFLAKE_WORKER_ID）。
_generator = SnowflakeGenerator(worker_id=settings.SNOWFLAKE_WORKER_ID)


def next_snowflake_id() -> int:
    """供 ORM 字段 ``default`` 使用的模块级发号入口。"""
    return _generator.next_id()
