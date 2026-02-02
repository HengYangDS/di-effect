"""Tests for Redis snapshot helpers."""

import pytest

from di_effect_db.redis import read_redis_snapshot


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


def test_read_redis_snapshot_decodes_values():
    snapshot = read_redis_snapshot(client=FakeRedis())
    assert snapshot['key:1']['type'] == 'string'
    assert snapshot['key:1']['value'] == 'value-1'
    assert snapshot['key:2']['type'] == 'hash'
    assert snapshot['key:2']['value']['a'] == '1'


def test_read_redis_snapshot_invalid_count():
    with pytest.raises(ValueError):
        read_redis_snapshot(client=FakeRedis(), count=0)
