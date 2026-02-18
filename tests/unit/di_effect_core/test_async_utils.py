"""Tests for async utils helpers."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import di_effect_core.concurrency.asyncio as async_utils_module

# ============================================================================
# Tests
# ============================================================================


def test_get_event_loop_safe_prefers_running(monkeypatch):
    sentinel = object()
    if hasattr(asyncio, 'get_running_loop'):
        monkeypatch.setattr(asyncio, 'get_running_loop', lambda: sentinel)
    else:
        monkeypatch.setattr(asyncio, 'get_running_loop', lambda: sentinel, raising=False)
    monkeypatch.setattr(asyncio, 'get_event_loop', lambda: object())
    assert async_utils_module.get_event_loop_safe() is sentinel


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
    assert async_utils_module.get_event_loop_safe() is sentinel
