"""Tests for Redis snapshot helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.db.redis import create_redis_client
from di_effect_adapters.db.redis import read_redis_snapshot

# ============================================================================
# Helpers
# ============================================================================


class FakeRedis:
    def __init__(self):
        self._data = {
            b'key:1': (b'string', b'value-1'),
            b'key:2': (b'hash', {b'a': b'1'}),
        }

    def scan(self, cursor=0, match=None, count=1000):
        keys = list(self._data.keys())
        return 0, keys

    def type(self, key):
        return self._data[key][0]

    def get(self, key):
        return self._data[key][1]

    def hgetall(self, key):
        return self._data[key][1]

    def lrange(self, key, start, end):
        return []

    def smembers(self, key):
        return set()

    def zrange(self, key, start, end, withscores=True):
        return []


class FakeRedisComplex:
    def __init__(self):
        self._data = {
            b'key:1': (b'string', b'value-1'),
            b'key:2': (b'list', [b'a', b'b']),
            b'key:3': (b'set', {b'a', b'b'}),
        }

    def scan(self, cursor=0, match=None, count=1000):
        return 0, list(self._data.keys())

    def type(self, key):
        return self._data[key][0]

    def get(self, key):
        return self._data[key][1]

    def lrange(self, key, start, end):
        return self._data[key][1]

    def smembers(self, key):
        return self._data[key][1]

    def hgetall(self, key):
        return {}

    def zrange(self, key, start, end, withscores=True):
        return []


class FakeRedisLoop:
    def __init__(self):
        self._data = {
            b'key:1': (b'string', b'value-1'),
        }
        self.calls = 0

    def scan(self, cursor=0, match=None, count=1000):
        self.calls += 1
        if self.calls == 1:
            return 1, list(self._data.keys())
        return 0, []

    def type(self, key):
        return self._data[key][0]

    def get(self, key):
        return self._data[key][1]

    def hgetall(self, key):
        return {}

    def lrange(self, key, start, end):
        return []

    def smembers(self, key):
        return set()

    def zrange(self, key, start, end, withscores=True):
        return []


class FakeRedisBadCursor(FakeRedisLoop):
    def scan(self, cursor=0, match=None, count=1000):
        return 'bad', list(self._data.keys())


class FakeRedisMixed:
    def __init__(self):
        self._data = {
            b'key:set': (b'set', {b'a', b'b'}),
            b'key:zset': (b'zset', [(b'a', 1.0), (b'b', 2.0)]),
            b'key:int': (b'string', 123),
        }

    def scan(self, cursor=0, match=None, count=1000):
        return 0, list(self._data.keys())

    def type(self, key):
        return self._data[key][0]

    def get(self, key):
        return self._data[key][1]

    def hgetall(self, key):
        return {}

    def lrange(self, key, start, end):
        return []

    def smembers(self, key):
        return self._data[key][1]

    def zrange(self, key, start, end, withscores=True):
        return self._data[key][1]


class FakeDriver:
    def __init__(self):
        self.calls = []

    def from_url(self, url, **kwargs):
        self.calls.append(('from_url', url, kwargs))
        return ('client', url, kwargs)

    class Redis:
        def __init__(self, **kwargs):
            self.kwargs = kwargs


# ============================================================================
# Tests
# ============================================================================


def test_read_redis_snapshot_decodes_values():
    snapshot = read_redis_snapshot(client=FakeRedis())
    assert snapshot['key:1']['type'] == 'string'
    assert snapshot['key:1']['value'] == 'value-1'
    assert snapshot['key:2']['type'] == 'hash'
    assert snapshot['key:2']['value']['a'] == '1'


def test_read_redis_snapshot_invalid_count():
    with pytest.raises(ValueError):
        read_redis_snapshot(client=FakeRedis(), count=0)


def test_read_redis_snapshot_include_types_and_decode_disabled():
    snapshot = read_redis_snapshot(client=FakeRedisComplex(), include_types=('list',), decode=True)
    assert list(snapshot.keys()) == ['key:2']
    assert snapshot['key:2']['type'] == 'list'

    raw_snapshot = read_redis_snapshot(client=FakeRedisComplex(), decode=False)
    assert "b'key:1'" in raw_snapshot


def test_read_redis_snapshot_scan_invalid():
    class _BadRedis(FakeRedis):
        def scan(self, cursor=0, match=None, count=1000):
            return 'bad'

    with pytest.raises(ValueError):
        read_redis_snapshot(client=_BadRedis())


def test_read_redis_snapshot_cursor_loop():
    client = FakeRedisLoop()
    snapshot = read_redis_snapshot(client=client)
    assert snapshot['key:1']['value'] == 'value-1'
    assert client.calls == 2


def test_read_redis_snapshot_bad_cursor_coerced():
    snapshot = read_redis_snapshot(client=FakeRedisBadCursor())
    assert snapshot['key:1']['value'] == 'value-1'


def test_read_redis_snapshot_include_set_and_zset():
    snapshot = read_redis_snapshot(client=FakeRedisMixed(), include_types=('set', 'zset'))
    assert 'key:set' in snapshot
    assert 'key:zset' in snapshot
    assert snapshot['key:set']['type'] == 'set'
    assert snapshot['key:zset']['type'] == 'zset'


def test_read_redis_snapshot_decodes_non_string_value():
    snapshot = read_redis_snapshot(client=FakeRedisMixed(), include_types=('string',))
    assert snapshot['key:int']['value'] == 123


def test_create_redis_client_url_and_args():
    driver = FakeDriver()
    client = create_redis_client(url='redis://localhost:6379/0', module=driver, socket_timeout=1)
    assert client[0] == 'client'
    assert driver.calls


def test_create_redis_client_invalid_args_and_missing_class():
    with pytest.raises(ValueError):
        create_redis_client(host='localhost', port=0, module=FakeDriver())
    with pytest.raises(ValueError):
        create_redis_client(host='localhost', port=6379, db=-1, module=FakeDriver())

    class _NoRedis:
        pass

    with pytest.raises(AttributeError):
        create_redis_client(host='localhost', module=_NoRedis())


def test_read_redis_snapshot_creates_client_from_url():
    class _Driver:
        def __init__(self):
            self.calls = []

        def from_url(self, url, **kwargs):
            self.calls.append(('from_url', url, kwargs))
            return FakeRedis()

    driver = _Driver()
    snapshot = read_redis_snapshot(url='redis://localhost:6379/0', module=driver)
    assert snapshot['key:1']['value'] == 'value-1'
    assert driver.calls
