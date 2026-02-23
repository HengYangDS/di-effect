"""Tests for checkpoint stores."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_data.checkpoints import MemoryCheckpointStore
from di_effect_data.checkpoints import PostgresCheckpointStore
from di_effect_data.checkpoints import RedisCheckpointStore
from di_effect_data.checkpoints import resolve_checkpoint_store

# ============================================================================
# Helpers
# ============================================================================


class _FakeRedis:
    def __init__(self) -> None:
        self._items = {}

    def get(self, key):
        return self._items.get(key)

    def set(self, key, value):
        self._items[key] = value
        return True


class _FakeCursor:
    def __init__(self, store):
        self._store = store
        self._result = None

    def execute(self, query, params=None):
        normalized = query.strip().lower()
        if normalized.startswith('select'):
            key = params[0]
            payload = self._store.get(key)
            self._result = (payload,) if payload is not None else None
            return
        if normalized.startswith('insert'):
            key = params[0]
            payload = params[1]
            self._store[key] = payload
            return
        return

    def fetchone(self):
        return self._result

    def close(self):
        return None


class _FakeConnection:
    def __init__(self) -> None:
        self._store = {}
        self.commits = 0

    def cursor(self):
        return _FakeCursor(self._store)

    def commit(self):
        self.commits += 1


class _NoCloseCursor:
    close = None

    def __init__(self, store):
        self._store = store
        self._result = None

    def execute(self, query, params=None):
        normalized = query.strip().lower()
        if normalized.startswith('select'):
            key = params[0]
            payload = self._store.get(key)
            self._result = (payload,) if payload is not None else None
            return
        if normalized.startswith('insert'):
            key = params[0]
            payload = params[1]
            self._store[key] = payload
            return
        return

    def fetchone(self):
        return self._result


class _NoCommitConnection:
    def __init__(self) -> None:
        self._store = {}

    def cursor(self):
        return _NoCloseCursor(self._store)


# ============================================================================
# Tests
# ============================================================================


def test_memory_checkpoint_store_roundtrip():
    store = MemoryCheckpointStore()
    store.save('orders', {'last_source_seq': 1})
    assert store.load('orders') == {'last_source_seq': 1}


def test_memory_checkpoint_store_requires_mapping():
    store = MemoryCheckpointStore()
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])


def test_file_checkpoint_store_roundtrip(tmp_path: Path):
    path = tmp_path / 'checkpoint.json'
    store = FileCheckpointStore(str(path))
    store.save('orders', {'last_source_seq': 2})
    assert store.load('orders') == {'last_source_seq': 2}


def test_file_checkpoint_store_missing_file_returns_none(tmp_path: Path):
    path = tmp_path / 'missing.json'
    store = FileCheckpointStore(str(path))
    assert store.load('orders') is None


def test_file_checkpoint_store_save_requires_mapping(tmp_path: Path):
    path = tmp_path / 'checkpoint.json'
    store = FileCheckpointStore(str(path))
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])


def test_file_checkpoint_store_directory(tmp_path: Path):
    store = FileCheckpointStore(str(tmp_path))
    store.save('orders:cdc', {'last_source_seq': 3})
    assert store.load('orders:cdc') == {'last_source_seq': 3}


def test_file_checkpoint_store_rejects_non_mapping(tmp_path: Path):
    path = tmp_path / 'bad.json'
    path.write_text('[1, 2, 3]', encoding='utf-8')
    store = FileCheckpointStore(str(path))
    with pytest.raises(TypeError):
        store.load('orders')


def test_redis_checkpoint_store_roundtrip():
    store = RedisCheckpointStore(client=_FakeRedis())
    store.save('orders', {'last_source_seq': 5})
    assert store.load('orders') == {'last_source_seq': 5}


def test_redis_checkpoint_store_load_missing_key():
    store = RedisCheckpointStore(client=_FakeRedis())
    assert store.load('missing') is None


def test_redis_checkpoint_store_load_bytes_payload():
    client = _FakeRedis()
    client.set('orders', b'{"last_source_seq": 5}')
    store = RedisCheckpointStore(client=client)
    assert store.load('orders') == {'last_source_seq': 5}


def test_redis_checkpoint_store_load_invalid_payload():
    client = _FakeRedis()
    client.set('orders', '[1, 2]')
    store = RedisCheckpointStore(client=client)
    with pytest.raises(TypeError):
        store.load('orders')


def test_redis_checkpoint_store_requires_client():
    with pytest.raises(ValueError):
        RedisCheckpointStore()
    with pytest.raises(ValueError):
        RedisCheckpointStore(client=_FakeRedis(), extra=True)


def test_redis_checkpoint_store_save_requires_mapping():
    store = RedisCheckpointStore(client=_FakeRedis())
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])


def test_postgres_checkpoint_store_roundtrip():
    connection = _FakeConnection()
    store = PostgresCheckpointStore(connection=connection)
    store.save('orders', {'last_source_seq': 6})
    assert store.load('orders') == {'last_source_seq': 6}


def test_postgres_checkpoint_store_requires_connection():
    with pytest.raises(ValueError):
        PostgresCheckpointStore()
    with pytest.raises(ValueError):
        PostgresCheckpointStore(connection=_FakeConnection(), extra=True)


def test_postgres_checkpoint_store_rejects_invalid_table():
    with pytest.raises(ValueError, match='table must be a valid'):
        PostgresCheckpointStore(connection=_FakeConnection(), table='bad-table')


def test_postgres_checkpoint_store_load_missing_and_mapping_payload():
    class _Cursor:
        def __init__(self, row):
            self._row = row

        def execute(self, query, params=None):
            return None

        def fetchone(self):
            return self._row

        def close(self):
            return None

    class _Conn:
        def __init__(self, row):
            self._row = row

        def cursor(self):
            return _Cursor(self._row)

    store = PostgresCheckpointStore(connection=_Conn(None))
    assert store.load('missing') is None

    mapping_payload = {'last_source_seq': 9}
    store = PostgresCheckpointStore(connection=_Conn((mapping_payload,)))
    assert store.load('orders') == mapping_payload


def test_postgres_checkpoint_store_load_none_payload():
    class _Cursor:
        def execute(self, query, params=None):
            return None

        def fetchone(self):
            return (None,)

        def close(self):
            return None

    class _Conn:
        def cursor(self):
            return _Cursor()

    store = PostgresCheckpointStore(connection=_Conn())
    assert store.load('orders') is None


@pytest.mark.parametrize(
    'payload',
    [
        b'{"last_source_seq": 12}',
        bytearray(b'{"last_source_seq": 12}'),
        memoryview(b'{"last_source_seq": 12}'),
    ],
)
def test_postgres_checkpoint_store_load_bytes_payload(payload):
    class _Cursor:
        def execute(self, query, params=None):
            return None

        def fetchone(self):
            return (payload,)

        def close(self):
            return None

    class _Conn:
        def cursor(self):
            return _Cursor()

    store = PostgresCheckpointStore(connection=_Conn())
    assert store.load('orders') == {'last_source_seq': 12}


def test_postgres_checkpoint_store_rejects_non_mapping_payload():
    class _Cursor:
        def execute(self, query, params=None):
            return None

        def fetchone(self):
            return ('[1, 2]',)

        def close(self):
            return None

    class _Conn:
        def cursor(self):
            return _Cursor()

    store = PostgresCheckpointStore(connection=_Conn())
    with pytest.raises(TypeError):
        store.load('orders')


def test_postgres_checkpoint_store_save_requires_mapping():
    store = PostgresCheckpointStore(connection=_FakeConnection())
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])


def test_postgres_checkpoint_store_missing_commit_and_close():
    connection = _NoCommitConnection()
    store = PostgresCheckpointStore(connection=connection)
    store.save('orders', {'last_source_seq': 11})
    assert store.load('orders') == {'last_source_seq': 11}


def test_resolve_checkpoint_store_file(tmp_path: Path):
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


def test_resolve_checkpoint_store_with_factories():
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


def test_resolve_checkpoint_store_requires_uri():
    with pytest.raises(ValueError):
        resolve_checkpoint_store({'checkpoint.store.type': 'file'})


def test_resolve_checkpoint_store_requires_uri_when_type_set():
    with pytest.raises(ValueError):
        resolve_checkpoint_store({'checkpoint.store.type': 'redis'})


def test_resolve_checkpoint_store_factories_missing_type():
    factories = {'redis': lambda meta: RedisCheckpointStore(client=_FakeRedis())}
    with pytest.raises(ValueError):
        resolve_checkpoint_store(
            {
                'checkpoint.store.type': 'postgres',
                'checkpoint.store.uri': 'postgres://user:pass@localhost:5432/db',
            },
            factories=factories,
        )


def test_resolve_checkpoint_store_unknown_type():
    with pytest.raises(ValueError):
        resolve_checkpoint_store(
            {'checkpoint.store.type': 'unknown', 'checkpoint.store.uri': 'x://y'}
        )
