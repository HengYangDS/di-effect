"""Tests for Redis snapshot registration."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.connectors.registration.cache.redis.register import (
    register_redis_snapshot_io,
)
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Tests
# ============================================================================


def test_register_redis_snapshot_io_reads_snapshot() -> None:
    class _StubRedis:
        def scan(self, cursor: int = 0, match: object = None, count: int = 1000) -> object:
            return 0, [b"key"]

        def type(self, key: object) -> bytes:
            return b"string"

        def get(self, key: object) -> bytes:
            return b"value"

    manager = IOManager()
    register_redis_snapshot_io(manager, client=_StubRedis())
    snapshot = manager.read({"source.type": "redis"})
    assert snapshot["key"]["type"] == "string"
    assert snapshot["key"]["value"] == "value"
