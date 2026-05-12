"""Shared stubs for ADBC execution tests."""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: bool, module: Optional[object] = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: str = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


class DummyCursor:
    def __init__(self) -> None:
        self.calls = []
        self.rowcount = 3

    def execute(self, sql: str, params: Optional[Mapping[str, object]] = None) -> None:
        self.calls.append((sql, params))

    def fetch_arrow_table(self) -> object:
        return {'arrow': True}

    def fetchall(self) -> object:
        return [('row', 1)]

    def close(self) -> None:
        self.calls.append(('close', None))


class DummyConnection:
    def __init__(self, cursor: object) -> None:
        self._cursor = cursor

    def cursor(self) -> object:
        return self._cursor


class DummyDbapi:
    def __init__(self) -> None:
        self.calls = []

    def connect(self, *args: object, **kwargs: object) -> object:
        self.calls.append((args, kwargs))
        return object()
