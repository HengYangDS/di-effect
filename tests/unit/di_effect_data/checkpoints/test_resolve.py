"""Tests for checkpoint store resolution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

import pytest

from di_effect_data.checkpoints.resolve import resolve_checkpoint_store
from di_effect_data.checkpoints.stores.postgres import PostgresCheckpointStore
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


class _FakeCursor:
    def __init__(self, store: Dict[str, object]) -> None:
        self._store = store
        self._result: Optional[Tuple[object]] = None

    def execute(self, query: str, params: Optional[Tuple[object, ...]] = None) -> None:
        normalized = query.strip().lower()
        if params is None:
            return
        if normalized.startswith('select'):
            key = str(params[0])
            payload = self._store.get(key)
            self._result = (payload,) if payload is not None else None
            return
        if normalized.startswith('insert'):
            key = str(params[0])
            payload = params[1]
            self._store[key] = payload

    def fetchone(self) -> Optional[Tuple[object]]:
        return self._result

    def close(self) -> None:
        return None


class _FakeConnection:
    def __init__(self) -> None:
        self._store: Dict[str, object] = {}

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self._store)

    def commit(self) -> None:
        return None


# ============================================================================
# Tests
# ============================================================================


def test_resolve_checkpoint_store_file(tmp_path: Path) -> None:
    path = tmp_path / 'checkpoint.json'
    store_type, store = resolve_checkpoint_store(
        {
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(path),
        }
    )
    assert store_type == 'file'
    store.save('orders', {'last_source_seq': 4})
    assert store.load('orders') == {'last_source_seq': 4}


def test_resolve_checkpoint_store_with_factories() -> None:
    factories = {
        'redis': lambda meta: RedisCheckpointStore(client=_FakeRedis()),
        'postgres': lambda meta: PostgresCheckpointStore(connection=_FakeConnection()),
    }
    store_type, store = resolve_checkpoint_store(
        {
            'checkpoint.store.type': 'redis',
            'checkpoint.store.uri': 'redis://localhost:6379/0',
        },
        factories=factories,
    )
    assert store_type == 'redis'
    store.save('orders', {'last_source_seq': 7})
    assert store.load('orders') == {'last_source_seq': 7}

    store_type, store = resolve_checkpoint_store(
        {
            'checkpoint.store.type': 'postgres',
            'checkpoint.store.uri': 'postgres://user:pass@localhost:5432/db',
        },
        factories=factories,
    )
    assert store_type == 'postgres'
    store.save('orders', {'last_source_seq': 8})
    assert store.load('orders') == {'last_source_seq': 8}


def test_resolve_checkpoint_store_requires_uri() -> None:
    with pytest.raises(ValueError):
        resolve_checkpoint_store({'checkpoint.store.type': 'file'})


def test_resolve_checkpoint_store_requires_uri_when_type_set() -> None:
    with pytest.raises(ValueError):
        resolve_checkpoint_store({'checkpoint.store.type': 'redis'})


def test_resolve_checkpoint_store_factories_missing_type() -> None:
    factories = {'redis': lambda meta: RedisCheckpointStore(client=_FakeRedis())}
    with pytest.raises(ValueError):
        resolve_checkpoint_store(
            {
                'checkpoint.store.type': 'postgres',
                'checkpoint.store.uri': 'postgres://user:pass@localhost:5432/db',
            },
            factories=factories,
        )


def test_resolve_checkpoint_store_unknown_type() -> None:
    with pytest.raises(ValueError):
        resolve_checkpoint_store(
            {'checkpoint.store.type': 'unknown', 'checkpoint.store.uri': 'x://y'}
        )
