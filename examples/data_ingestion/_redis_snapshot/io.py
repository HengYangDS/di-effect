"""IO helpers for the Redis snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_data.io_runtime import IOManager
from di_effect_data.dataeng.io_connectors.registry import register_file_io
from di_effect_data.dataeng.io_connectors.registry import register_redis_snapshot_io

# ============================================================================
# Helpers
# ============================================================================


def _key_starts_with(key: object, prefix: str) -> bool:
    """Return key starts with."""
    if isinstance(key, bytes):
        return key.decode('utf-8').startswith(prefix)
    return str(key).startswith(prefix)


class _FakeRedis:
    """Private fake Redis."""

    def __init__(self, store: Mapping[object, Mapping[str, object]]) -> None:
        self._store = store

    def scan(
        self, cursor: int = 0, match: object = None, count: int = 1000
    ) -> Tuple[int, List[object]]:
        _ = (cursor, count)
        keys = list(self._store.keys())
        if isinstance(match, str) and match:
            prefix = match.split('*', 1)[0]
            keys = [key for key in keys if _key_starts_with(key, prefix)]
        return 0, keys

    def type(self, key: object) -> object:
        return self._store[key]['type']

    def get(self, key: object) -> object:
        return self._store[key]['value']

    def hgetall(self, key: object) -> object:
        return self._store[key]['value']

    def lrange(self, key: object, start: int, end: int) -> object:
        _ = (start, end)
        return self._store[key]['value']

    def smembers(self, key: object) -> object:
        return self._store[key]['value']

    def zrange(self, key: object, start: int, end: int, withscores: bool = False) -> object:
        _ = (start, end, withscores)
        return self._store[key]['value']


def _build_store() -> Dict[object, Mapping[str, object]]:
    """Build store."""
    return {
        b'positions:600000.SH': {'type': b'string', 'value': b'long'},
        b'positions:meta': {'type': b'hash', 'value': {b'count': b'2', b'source': b'mysql'}},
        b'ignored:1': {'type': b'string', 'value': b'skip'},
    }


def _build_io_manager(store: Mapping[object, Mapping[str, object]]) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_redis_snapshot_io(manager, client=_FakeRedis(store))
    register_file_io(manager)
    return manager
