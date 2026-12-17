"""Tests for the Redis client, settings and snapshot helpers."""

import pytest

from di_effect_adapters.cache.redis import create_redis_client
from di_effect_adapters.cache.redis import read_redis_snapshot
from di_effect_adapters.cache.redis_settings import resolve_redis_settings

# ============================================================================
# Fakes
# ============================================================================


class FakeRedis:
    def __init__(self) -> None:
        self._data = {
            b"key:1": (b"string", b"value-1"),
            b"key:2": (b"hash", {b"a": b"1"}),
        }

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return 0, list(self._data.keys())

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return self._data[key][1]

    def lrange(self, key: object, start: object, end: object) -> object:
        return []

    def smembers(self, key: object) -> object:
        return set()

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return []


class FakeRedisComplex:
    def __init__(self) -> None:
        self._data = {
            b"key:1": (b"string", b"value-1"),
            b"key:2": (b"list", [b"a", b"b"]),
            b"key:3": (b"set", {b"a", b"b"}),
        }

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return 0, list(self._data.keys())

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def lrange(self, key: object, start: object, end: object) -> object:
        return self._data[key][1]

    def smembers(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return {}

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return []


class FakeRedisLoop:
    def __init__(self) -> None:
        self._data = {
            b"key:1": (b"string", b"value-1"),
        }
        self.calls = 0

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        self.calls += 1
        if self.calls == 1:
            return 1, list(self._data.keys())
        return 0, []

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return {}

    def lrange(self, key: object, start: object, end: object) -> object:
        return []

    def smembers(self, key: object) -> object:
        return set()

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return []


class FakeRedisBadCursor(FakeRedisLoop):
    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return "bad", list(self._data.keys())


class FakeRedisMixed:
    def __init__(self) -> None:
        self._data = {
            b"key:set": (b"set", {b"a", b"b"}),
            b"key:zset": (b"zset", [(b"a", 1.0), (b"b", 2.0)]),
            b"key:int": (b"string", 123),
        }

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return 0, list(self._data.keys())

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return {}

    def lrange(self, key: object, start: object, end: object) -> object:
        return []

    def smembers(self, key: object) -> object:
        return self._data[key][1]

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return self._data[key][1]


class FakeDriver:
    def __init__(self) -> None:
        self.calls = []

    def from_url(self, url: object, **kwargs: object) -> object:
        self.calls.append(("from_url", url, kwargs))
        return ("client", url, kwargs)

    class Redis:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs


# ============================================================================
# Tests
# ============================================================================


def test_resolve_redis_settings_defaults_to_localhost(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DI_EFFECT_REDIS_HOST", raising=False)
    monkeypatch.delenv("DI_EFFECT_REDIS_PORT", raising=False)
    monkeypatch.delenv("DI_EFFECT_REDIS_DB", raising=False)
    monkeypatch.delenv("DI_EFFECT_DEFAULT_HOST", raising=False)

    settings = resolve_redis_settings()

    assert settings.host == "localhost"
    assert settings.port == 6379
    assert settings.db == 0


def test_resolve_redis_settings_prefers_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DI_EFFECT_REDIS_HOST", "cache.internal")
    monkeypatch.setenv("DI_EFFECT_REDIS_PORT", "6380")
    monkeypatch.setenv("DI_EFFECT_REDIS_DB", "2")
    monkeypatch.setenv("DI_EFFECT_DEFAULT_HOST", "localhost")

    settings = resolve_redis_settings()

    assert settings.host == "cache.internal"
    assert settings.port == 6380
    assert settings.db == 2


def test_read_redis_snapshot_decodes_values() -> None:
    snapshot = read_redis_snapshot(client=FakeRedis())
    assert snapshot["key:1"]["type"] == "string"
    assert snapshot["key:1"]["value"] == "value-1"
    assert snapshot["key:2"]["type"] == "hash"
    assert snapshot["key:2"]["value"]["a"] == "1"


def test_read_redis_snapshot_invalid_count() -> None:
    with pytest.raises(ValueError):
        read_redis_snapshot(client=FakeRedis(), count=0)


def test_read_redis_snapshot_include_types_and_decode_disabled() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisComplex(), include_types=("list",), decode=True)
    assert list(snapshot.keys()) == ["key:2"]
    assert snapshot["key:2"]["type"] == "list"

    raw_snapshot = read_redis_snapshot(client=FakeRedisComplex(), decode=False)
    assert "b'key:1'" in raw_snapshot


def test_read_redis_snapshot_scan_invalid() -> None:
    class _BadRedis(FakeRedis):
        def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> str:
            return "bad"

    with pytest.raises(ValueError):
        read_redis_snapshot(client=_BadRedis())


def test_read_redis_snapshot_cursor_loop() -> None:
    client = FakeRedisLoop()
    snapshot = read_redis_snapshot(client=client)
    assert snapshot["key:1"]["value"] == "value-1"
    assert client.calls == 2


def test_read_redis_snapshot_bad_cursor_coerced() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisBadCursor())
    assert snapshot["key:1"]["value"] == "value-1"


def test_read_redis_snapshot_include_set_and_zset() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisMixed(), include_types=("set", "zset"))
    assert "key:set" in snapshot
    assert "key:zset" in snapshot
    assert snapshot["key:set"]["type"] == "set"
    assert snapshot["key:zset"]["type"] == "zset"


def test_read_redis_snapshot_decodes_non_string_value() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisMixed(), include_types=("string",))
    assert snapshot["key:int"]["value"] == 123


def test_create_redis_client_url_and_args() -> None:
    driver = FakeDriver()
    client = create_redis_client(url="redis://localhost:6379/0", module=driver, socket_timeout=1)
    assert client[0] == "client"
    assert driver.calls


def test_create_redis_client_prefers_url() -> None:
    calls = []

    class Driver:
        @staticmethod
        def from_url(url: object, **kwargs: object) -> str:
            calls.append((url, kwargs))
            return "redis-url"

    client = create_redis_client(url="redis://localhost/0", module=Driver, socket_timeout=1)
    assert client == "redis-url"
    assert calls == [("redis://localhost/0", {"socket_timeout": 1})]


def test_create_redis_client_falls_back_when_from_url_missing() -> None:
    calls = []

    class Driver:
        class Redis:
            def __init__(self, **kwargs: object) -> None:
                calls.append(kwargs)

    client = create_redis_client(url="redis://localhost/0", module=Driver)
    assert isinstance(client, Driver.Redis)
    assert calls == [{"host": "localhost", "port": 6379, "db": 0}]


def test_create_redis_client_uses_class() -> None:
    calls = []

    class Driver:
        class Redis:
            def __init__(self, **kwargs: object) -> None:
                calls.append(kwargs)

    client = create_redis_client(host="localhost", port=6379, db=1, module=Driver)
    assert isinstance(client, Driver.Redis)
    assert calls == [{"host": "localhost", "port": 6379, "db": 1}]


def test_create_redis_client_invalid_args_and_missing_class() -> None:
    with pytest.raises(ValueError):
        create_redis_client(host="localhost", port=0, module=FakeDriver())
    with pytest.raises(ValueError):
        create_redis_client(host="localhost", port=6379, db=-1, module=FakeDriver())

    class _NoRedis:
        pass

    with pytest.raises(AttributeError):
        create_redis_client(host="localhost", module=_NoRedis())


def test_read_redis_snapshot_creates_client_from_url() -> None:
    class _Driver:
        def __init__(self) -> None:
            self.calls = []

        def from_url(self, url: object, **kwargs: object) -> object:
            self.calls.append(("from_url", url, kwargs))
            return FakeRedis()

    driver = _Driver()
    snapshot = read_redis_snapshot(url="redis://localhost:6379/0", module=driver)
    assert snapshot["key:1"]["value"] == "value-1"
    assert driver.calls


def test_read_redis_snapshot_decode_disabled_still_decodes_type() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisMixed(), decode=False, include_types=("set",))

    assert list(snapshot.keys()) == ["b'key:set'"]
    assert snapshot["b'key:set'"]["type"] == "set"
