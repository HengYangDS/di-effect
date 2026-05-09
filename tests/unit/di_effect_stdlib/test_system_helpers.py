"""Tests for stdlib system helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.runtime.system as system_module

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: object, module: object = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: object = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_file_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyFileLock:
        def __init__(self, path: object, timeout: object = None) -> None:
            self.path = path
            self.timeout = timeout

    class DummyModule:
        FileLock = DummyFileLock

    monkeypatch.setattr(system_module, '_FILELOCK', FakeOptional(True, DummyModule))
    lock = system_module.file_lock('path.txt', timeout=2.5)
    assert lock.path == 'path.txt'
    assert lock.timeout == 2.5


def test_file_lock_default_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyFileLock:
        def __init__(self, path: object, timeout: object = None) -> None:
            self.path = path
            self.timeout = timeout

    class DummyModule:
        FileLock = DummyFileLock

    monkeypatch.setattr(system_module, '_FILELOCK', FakeOptional(True, DummyModule))
    lock = system_module.file_lock('path.txt')
    assert lock.path == 'path.txt'
    assert lock.timeout is None
