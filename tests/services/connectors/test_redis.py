"""Service test of the Redis client factory: one round trip through a real server."""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Mapping

from di_effect_adapters.cache.redis import create_redis_client

# ============================================================================
# Tests
# ============================================================================


def test_redis_round_trip(integration_stack: Mapping[str, str]) -> None:
    url = f"redis://127.0.0.1:{integration_stack['DI_EFFECT_IT_REDIS_PORT']}/0"
    key = f"round-trip:{uuid.uuid4().hex}"

    writer = create_redis_client(url=url)
    try:
        assert writer.set(key, "written") is True
    finally:
        writer.close()

    reader = create_redis_client(url=url, decode_responses=True)
    try:
        value = reader.get(key)
    finally:
        reader.close()

    assert value == "written"
