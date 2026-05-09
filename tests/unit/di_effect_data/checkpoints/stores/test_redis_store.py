"""Tests for the Redis checkpoint store."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

import pytest

from di_effect_data.checkpoints.stores.redis import RedisCheckpointStore

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeRedis:
    def __init__(self) -> None:
        self._items: Dict[str, object] = {}

    def get(self, key: str) -> object:
        return self._items.get(key)

    def set(self, key: str, value: object) -> bool:
        self._items[key] = value
        return True


# ============================================================================
# Tests
# ============================================================================


def test_redis_checkpoint_store_roundtrip() -> None:
    store = RedisCheckpointStore(client=_FakeRedis())
    store.save('orders', {'last_source_seq': 5})
    assert store.load('orders') == {'last_source_seq': 5}


def test_redis_checkpoint_store_load_missing_key() -> None:
    store = RedisCheckpointStore(client=_FakeRedis())
    assert store.load('missing') is None


def test_redis_checkpoint_store_load_bytes_payload() -> None:
    client = _FakeRedis()
    client.set('orders', b'{"last_source_seq": 5}')
    store = RedisCheckpointStore(client=client)
    assert store.load('orders') == {'last_source_seq': 5}


def test_redis_checkpoint_store_load_invalid_payload() -> None:
    client = _FakeRedis()
    client.set('orders', '[1, 2]')
    store = RedisCheckpointStore(client=client)
    with pytest.raises(TypeError):
        store.load('orders')


def test_redis_checkpoint_store_requires_client() -> None:
    with pytest.raises(ValueError):
        RedisCheckpointStore()
    with pytest.raises(ValueError):
        RedisCheckpointStore(client=_FakeRedis(), extra=True)


def test_redis_checkpoint_store_save_requires_mapping() -> None:
    store = RedisCheckpointStore(client=_FakeRedis())
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])
