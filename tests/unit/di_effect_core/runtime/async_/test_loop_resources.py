"""Tests for di_effect_core.runtime.async_.loop_resources."""

# ============================================================================
# Imports
# ============================================================================

import threading
import weakref

import di_effect_core.runtime.async_.loop_resources as loop_resources

# ============================================================================
# Tests
# ============================================================================


class _Loop:
    pass


def test_get_loop_resource_reuses_loop_local_value(monkeypatch):
    loop = _Loop()
    resources = weakref.WeakKeyDictionary()
    lock = threading.Lock()
    created = []

    def factory():
        value = object()
        created.append(value)
        return value

    monkeypatch.setattr(loop_resources, 'get_event_loop_safe', lambda: loop)

    first = loop_resources.get_loop_resource(resources, lock, factory)
    second = loop_resources.get_loop_resource(resources, lock, factory)

    assert first is second
    assert created == [first]
