"""Regression tests for the 2026-12-30 repository audit findings in di-effect-adapters."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import cast

import pytest

from di_effect_adapters.cache import redis as redis_module
from di_effect_adapters.database.dolphindb.script import run_dolphindb_inline
from di_effect_adapters.database.dolphindb.sessions.reuse.pool import DolphinDbSessionReusePool
from di_effect_adapters.database.sqlalchemy.execution import SqlAlchemyExecutor
from di_effect_adapters.messaging import postgres as postgres_module
from di_effect_adapters.storage.ftp import read_ftp_object

# ============================================================================
# Tests
# ============================================================================


def test_sqlalchemy_fetch_uses_the_transaction_connection() -> None:
    class FakeResult:
        def fetchall(self) -> list[tuple[str, int]]:
            return [("row", 1)]

    class FakeConnection:
        def execute(self, statement: object, params: object) -> object:
            return FakeResult()

    class ConnectionContext:
        def __enter__(self) -> object:
            return FakeConnection()

        def __exit__(self, *_: object) -> bool:
            return False

    class FakeEngine:
        def begin(self) -> object:
            return ConnectionContext()

        def connect(self) -> object:
            raise AssertionError("connect must not be used inside a transaction")

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql: object) -> str:
            return f"text:{sql}"

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    with executor.transaction() as scoped:
        assert scoped.fetch_sql("SELECT 1") == [("row", 1)]


class _PostgresConnection:
    def __init__(self) -> None:
        self.rolled_back = 0

    def cursor(self) -> object:
        class Cursor:
            def execute(self, *_args: object) -> None:
                raise RuntimeError("bad insert")

            def close(self) -> None:
                return None

        return Cursor()

    def rollback(self) -> None:
        self.rolled_back += 1


def test_postgres_event_append_rolls_back_on_failure() -> None:
    connection = _PostgresConnection()
    event = type(
        "Event",
        (),
        {"event_id": "e", "event_type": "t", "payload": {}, "metadata": {}, "occurred_at": "now"},
    )()
    with pytest.raises(RuntimeError, match="bad insert"):
        postgres_module._append_stored_event(
            cast("Any", connection), table="events", event=cast("Any", event)
        )
    assert connection.rolled_back == 1


def test_ftp_path_is_checked_before_connecting() -> None:
    class _Stub:
        def __init__(self) -> None:
            self.connected = False

        def connect(self, *_args: object) -> None:
            self.connected = True

    stub = _Stub()
    with pytest.raises(ValueError, match="path"):
        read_ftp_object("ftp://localhost", ftp_class=lambda: stub)
    assert stub.connected is False


class _RecordingSession:
    def __init__(self) -> None:
        self.closed = False
        self.uploads: list[object] = []

    def upload(self, inputs: object) -> None:
        self.uploads.append(inputs)

    def run(self, script: str) -> object:
        if script.startswith("undef"):
            return None
        return "ok"

    def close(self) -> None:
        self.closed = True


def test_session_scope_discards_a_failed_session() -> None:
    created: list[_RecordingSession] = []

    def factory() -> object:
        session = _RecordingSession()
        created.append(session)
        return session

    pool = DolphinDbSessionReusePool("ddb://localhost", session_factory=factory)
    try:
        with pytest.raises(RuntimeError, match="boom"), pool.session_scope():
            raise RuntimeError("boom")
        assert created[0].closed is True
        with pool.session_scope() as session:
            assert session is not created[0]
    finally:
        pool.close()


def test_inline_script_cleans_up_when_upload_fails() -> None:
    class BrokenUpload:
        def __init__(self) -> None:
            self.undef_calls = 0

        def upload(self, _inputs: object) -> None:
            raise RuntimeError("upload failed")

        def run(self, script: str) -> object:
            if script.startswith("undef"):
                self.undef_calls += 1
            return None

    session = BrokenUpload()
    with pytest.raises(RuntimeError, match="upload failed"):
        run_dolphindb_inline(cast("Any", session), "x = 1", {"a": 1})
    assert session.undef_calls == 1


@pytest.mark.asyncio
async def test_redis_cache_stores_json_and_clears_only_its_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class DummyRedis:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.store: dict[object, object] = {}

        async def get(self, key: object) -> object:
            return self.store.get(key)

        async def set(self, key: object, value: object) -> None:
            self.store[key] = value

        async def setex(self, key: object, ttl: object, value: object) -> None:
            self.store[key] = value

        async def delete(self, *keys: object) -> None:
            for key in keys:
                self.store.pop(key, None)

        async def scan_iter(self, match: object = None) -> object:
            import fnmatch

            for key in list(self.store):
                if match is None or fnmatch.fnmatch(str(key), str(match)):
                    yield key

        async def flushdb(self) -> None:
            self.store.clear()

    class DummyOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature: object) -> object:
            return self

    monkeypatch.setattr(redis_module, "_AIREDIS", DummyOptional())
    cache = redis_module.RedisCache()
    await cache.set("own", {"a": 1})
    assert await cache.get("own") == {"a": 1}
    await cache.redis.set("other-service", b"x")
    await cache.clear()
    assert await cache.get("own") is None
    assert cache.redis.store == {"other-service": b"x"}
