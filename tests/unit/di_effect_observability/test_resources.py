"""Tests for di_effect_observability.runtime.resources."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

import di_effect_observability.runtime.resources as resources_module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_resources_without_psutil(monkeypatch: pytest.MonkeyPatch) -> None:
    class Missing:
        available = False

    monkeypatch.setattr(resources_module, "_PSUTIL", Missing())
    assert isinstance(resources_module.cpu_count(), int)
    assert resources_module.memory_rss() is None
    snapshot = resources_module.resource_snapshot()
    assert snapshot["rss_bytes"] is None


def test_resources_with_psutil(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyProcess:
        def __init__(self, pid: object) -> None:
            self.pid = pid

        def memory_info(self) -> object:
            return TestNamespace(rss=1234)

    class DummyPsutil:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def cpu_count() -> int:
            return 8

    dummy = DummyPsutil()
    dummy.Process = DummyProcess

    monkeypatch.setattr(resources_module, "_PSUTIL", dummy)
    assert resources_module.cpu_count() == 8
    assert resources_module.memory_rss() == 1234
    snapshot = resources_module.resource_snapshot()
    assert snapshot["rss_bytes"] == 1234


def test_resources_psutil_fallbacks(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyPsutil:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def cpu_count() -> None:
            return None

    def process(_pid: object) -> NoReturn:
        raise RuntimeError("boom")

    dummy = DummyPsutil()
    dummy.Process = process

    monkeypatch.setattr(resources_module, "_PSUTIL", dummy)
    assert isinstance(resources_module.cpu_count(), int)
    assert resources_module.memory_rss() is None


def test_resources_psutil_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyPsutil:
        available = True

        def require(self, _feature: object) -> object:
            return self

        @staticmethod
        def cpu_count() -> NoReturn:
            raise RuntimeError("boom")

    monkeypatch.setattr(resources_module, "_PSUTIL", DummyPsutil())
    assert isinstance(resources_module.cpu_count(), int)
