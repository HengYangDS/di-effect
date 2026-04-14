"""Tests for di-effect-system helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_stdlib.sys_.system as system_module

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available, module=None):
        self.available = available
        self._module = module

    def require(self, _feature=''):
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_file_lock(monkeypatch):
    class DummyFileLock:
        def __init__(self, path, timeout=None):
            self.path = path
            self.timeout = timeout

    class DummyModule:
        FileLock = DummyFileLock

    monkeypatch.setattr(system_module, '_FILELOCK', FakeOptional(True, DummyModule))
    lock = system_module.file_lock('path.txt', timeout=2.5)
    assert lock.path == 'path.txt'
    assert lock.timeout == 2.5


def test_file_lock_default_timeout(monkeypatch):
    class DummyFileLock:
        def __init__(self, path, timeout=None):
            self.path = path
            self.timeout = timeout

    class DummyModule:
        FileLock = DummyFileLock

    monkeypatch.setattr(system_module, '_FILELOCK', FakeOptional(True, DummyModule))
    lock = system_module.file_lock('path.txt')
    assert lock.path == 'path.txt'
    assert lock.timeout is None
