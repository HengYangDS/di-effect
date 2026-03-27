"""Tests for ``di_effect_core.concurrency.asyncio``."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import di_effect_core.concurrency.asyncio as concurrency_asyncio_module

# ============================================================================
# Tests
# ============================================================================


def test_get_event_loop_safe_prefers_running(monkeypatch):
    sentinel = object()
    if hasattr(asyncio, 'get_running_loop'):
        monkeypatch.setattr(asyncio, 'get_running_loop', lambda: sentinel)
    else:
        monkeypatch.setattr(asyncio, 'get_running_loop', lambda: sentinel, raising=False)
    monkeypatch.setattr(asyncio, 'get_event_loop', object)
    assert concurrency_asyncio_module.get_event_loop_safe() is sentinel


def test_get_event_loop_safe_falls_back(monkeypatch):
    sentinel = object()
    if hasattr(asyncio, 'get_running_loop'):
        monkeypatch.setattr(
            asyncio,
            'get_running_loop',
            lambda: (_ for _ in ()).throw(AttributeError()),
        )
    else:
        monkeypatch.setattr(
            asyncio,
            'get_running_loop',
            lambda: (_ for _ in ()).throw(AttributeError()),
            raising=False,
        )
    monkeypatch.setattr(asyncio, 'get_event_loop', lambda: sentinel)
    assert concurrency_asyncio_module.get_event_loop_safe() is sentinel
