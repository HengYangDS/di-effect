"""Tests for the Postgres checkpoint store."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Tuple

import pytest

from di_effect_data.checkpoints.stores.postgres import PostgresCheckpointStore

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeCursor:
    def __init__(self, store: Dict[str, object]) -> None:
        self._store = store
        self._result: Optional[Tuple[object]] = None

    def execute(self, query: str, params: Optional[Tuple[object, ...]] = None) -> None:
        normalized = query.strip().lower()
        if params is None:
            return
        if normalized.startswith('select'):
            key = params[0]
            payload = self._store.get(str(key))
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
        self.commits = 0

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self._store)

    def commit(self) -> None:
        self.commits += 1


class _NoCloseCursor:
    close = None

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


class _NoCommitConnection:
    def __init__(self) -> None:
        self._store: Dict[str, object] = {}

    def cursor(self) -> _NoCloseCursor:
        return _NoCloseCursor(self._store)


# ============================================================================
# Tests
# ============================================================================


def test_postgres_checkpoint_store_roundtrip() -> None:
    connection = _FakeConnection()
    store = PostgresCheckpointStore(connection=connection)
    store.save('orders', {'last_source_seq': 6})
    assert store.load('orders') == {'last_source_seq': 6}


def test_postgres_checkpoint_store_requires_connection() -> None:
    with pytest.raises(ValueError):
        PostgresCheckpointStore()
    with pytest.raises(ValueError):
        PostgresCheckpointStore(connection=_FakeConnection(), extra=True)


def test_postgres_checkpoint_store_rejects_invalid_table() -> None:
    with pytest.raises(ValueError, match='table must be a valid'):
        PostgresCheckpointStore(connection=_FakeConnection(), table='bad-table')


def test_postgres_checkpoint_store_load_missing_and_mapping_payload() -> None:
    class _Cursor:
        def __init__(self, row: Optional[Tuple[object]]) -> None:
            self._row = row

        def execute(self, query: str, params: Optional[Tuple[object, ...]] = None) -> None:
            del query
            del params

        def fetchone(self) -> Optional[Tuple[object]]:
            return self._row

        def close(self) -> None:
            return None

    class _Conn:
        def __init__(self, row: Optional[Tuple[object]]) -> None:
            self._row = row

        def cursor(self) -> _Cursor:
            return _Cursor(self._row)

    store = PostgresCheckpointStore(connection=_Conn(None))
    assert store.load('missing') is None

    mapping_payload = {'last_source_seq': 9}
    store = PostgresCheckpointStore(connection=_Conn((mapping_payload,)))
    assert store.load('orders') == mapping_payload


def test_postgres_checkpoint_store_load_none_payload() -> None:
    class _Cursor:
        def execute(self, query: str, params: Optional[Tuple[object, ...]] = None) -> None:
            del query
            del params

        def fetchone(self) -> Tuple[None]:
            return (None,)

        def close(self) -> None:
            return None

    class _Conn:
        def cursor(self) -> _Cursor:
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
def test_postgres_checkpoint_store_load_bytes_payload(payload: object) -> None:
    class _Cursor:
        def execute(self, query: str, params: Optional[Tuple[object, ...]] = None) -> None:
            del query
            del params

        def fetchone(self) -> Tuple[object]:
            return (payload,)

        def close(self) -> None:
            return None

    class _Conn:
        def cursor(self) -> _Cursor:
            return _Cursor()

    store = PostgresCheckpointStore(connection=_Conn())
    assert store.load('orders') == {'last_source_seq': 12}


def test_postgres_checkpoint_store_rejects_non_mapping_payload() -> None:
    class _Cursor:
        def execute(self, query: str, params: Optional[Tuple[object, ...]] = None) -> None:
            del query
            del params

        def fetchone(self) -> Tuple[str]:
            return ('[1, 2]',)

        def close(self) -> None:
            return None

    class _Conn:
        def cursor(self) -> _Cursor:
            return _Cursor()

    store = PostgresCheckpointStore(connection=_Conn())
    with pytest.raises(TypeError):
        store.load('orders')


def test_postgres_checkpoint_store_save_requires_mapping() -> None:
    store = PostgresCheckpointStore(connection=_FakeConnection())
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])


def test_postgres_checkpoint_store_missing_commit_and_close() -> None:
    connection = _NoCommitConnection()
    store = PostgresCheckpointStore(connection=connection)
    store.save('orders', {'last_source_seq': 11})
    assert store.load('orders') == {'last_source_seq': 11}
