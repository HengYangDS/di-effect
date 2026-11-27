"""Tests for Redis IO specs."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.redis import redis_source

# ============================================================================
# Tests
# ============================================================================


def test_redis_source_merges_optional_params() -> None:
    metadata = redis_source(
        "redis://localhost:6379/0",
        match="orders:*",
        decode=False,
        count=50,
        params={"db": 0},
    )
    assert metadata == {
        "source.type": "redis",
        "source.uri": "redis://localhost:6379/0",
        "source.params": {"db": 0, "match": "orders:*", "decode": False, "count": 50},
    }
