"""Tests for ``di_effect_core.concurrency.asyncio``."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import threading
import weakref

import pytest

import di_effect_core.concurrency.asyncio as concurrency_asyncio_module

# ============================================================================
# Private Helpers
# ============================================================================


class _Loop:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_get_event_loop_safe_prefers_running(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()
    if hasattr(asyncio, "get_running_loop"):
        monkeypatch.setattr(asyncio, "get_running_loop", lambda: sentinel)
    else:
        monkeypatch.setattr(asyncio, "get_running_loop", lambda: sentinel, raising=False)
    monkeypatch.setattr(asyncio, "get_event_loop", object)
    assert concurrency_asyncio_module.get_event_loop_safe() is sentinel


def test_get_event_loop_safe_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()
    if hasattr(asyncio, "get_running_loop"):
        monkeypatch.setattr(
            asyncio,
            "get_running_loop",
            lambda: (_ for _ in ()).throw(AttributeError()),
        )
    else:
        monkeypatch.setattr(
            asyncio,
            "get_running_loop",
            lambda: (_ for _ in ()).throw(AttributeError()),
            raising=False,
        )
    monkeypatch.setattr(asyncio, "get_event_loop", lambda: sentinel)
    assert concurrency_asyncio_module.get_event_loop_safe() is sentinel


def test_get_loop_resource_reuses_loop_local_value(monkeypatch: pytest.MonkeyPatch) -> None:
    loop = _Loop()
    resources = weakref.WeakKeyDictionary()
    lock = threading.Lock()
    created = []

    def factory() -> object:
        value = object()
        created.append(value)
        return value

    monkeypatch.setattr(concurrency_asyncio_module, "get_event_loop_safe", lambda: loop)

    first = concurrency_asyncio_module.get_loop_resource(resources, lock, factory)
    second = concurrency_asyncio_module.get_loop_resource(resources, lock, factory)

    assert first is second
    assert created == [first]
