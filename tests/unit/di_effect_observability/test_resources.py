"""Tests for observability resources."""

# ============================================================================
# Imports
# ============================================================================

import types

import di_effect_observability.resources as resources_module

# ============================================================================
# Tests
# ============================================================================


def test_resources_without_psutil(monkeypatch):
    class Missing:
        available = False

    monkeypatch.setattr(resources_module, '_PSUTIL', Missing())
    assert isinstance(resources_module.cpu_count(), int)
    assert resources_module.memory_rss() is None
    snapshot = resources_module.resource_snapshot()
    assert snapshot['rss_bytes'] is None


def test_resources_with_psutil(monkeypatch):
    class DummyProcess:
        def __init__(self, pid):
            self.pid = pid

        def memory_info(self):
            return types.SimpleNamespace(rss=1234)

    class DummyPsutil:
        available = True

        def require(self, _feature):
            return self

        @staticmethod
        def cpu_count():
            return 8

    dummy = DummyPsutil()
    dummy.Process = lambda pid: DummyProcess(pid)

    monkeypatch.setattr(resources_module, '_PSUTIL', dummy)
    assert resources_module.cpu_count() == 8
    assert resources_module.memory_rss() == 1234
    snapshot = resources_module.resource_snapshot()
    assert snapshot['rss_bytes'] == 1234


def test_resources_psutil_fallbacks(monkeypatch):
    class DummyPsutil:
        available = True

        def require(self, _feature):
            return self

        @staticmethod
        def cpu_count():
            return None

    def process(_pid):
        raise RuntimeError('boom')

    dummy = DummyPsutil()
    dummy.Process = process

    monkeypatch.setattr(resources_module, '_PSUTIL', dummy)
    assert isinstance(resources_module.cpu_count(), int)
    assert resources_module.memory_rss() is None


def test_resources_psutil_exception(monkeypatch):
    class DummyPsutil:
        available = True

        def require(self, _feature):
            return self

        @staticmethod
        def cpu_count():
            raise RuntimeError('boom')

    monkeypatch.setattr(resources_module, '_PSUTIL', DummyPsutil())
    assert isinstance(resources_module.cpu_count(), int)
