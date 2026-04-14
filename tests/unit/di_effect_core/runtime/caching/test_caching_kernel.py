"""Tests for caching kernel helpers."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

import di_effect_core.runtime.caching.kernel as kernel_module
from di_effect_core.runtime.caching.kernel import build_async_cache_decorator
from di_effect_core.runtime.caching.kernel import build_async_cached_wrapper
from di_effect_core.runtime.caching.kernel import is_cache_hit_not_none

# ============================================================================
# Helpers
# ============================================================================


def _run(coro):
    """Run."""
    if hasattr(asyncio, 'run'):
        return asyncio.run(coro)
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(None)


# ============================================================================
# Tests
# ============================================================================


def test_build_async_cached_wrapper_caches_result():
    cache = {}
    calls = []

    async def getter(key):
        return cache.get(key)

    async def setter(key, value):
        cache[key] = value

    async def func(value):
        calls.append(value)
        return value * 2

    def key_generator(_func, args, _kwargs):
        return f'k:{args[0]}'

    wrapper = build_async_cached_wrapper(
        func,
        key_generator,
        getter,
        setter,
        cache_errors=False,
        feature='test.cached',
        is_cached=is_cache_hit_not_none,
    )

    async def _exercise():
        first = await wrapper(3)
        second = await wrapper(3)
        return first, second

    first, second = _run(_exercise())

    assert first == 6
    assert second == 6
    assert calls == [3]


def test_build_async_cache_decorator_caches_result():
    cache = {}
    calls = []

    async def getter(key):
        return cache.get(key)

    async def setter(key, value):
        cache[key] = value

    async def func(value):
        calls.append(value)
        return value + 1

    def key_func(_func, args, _kwargs):
        return f'key:{args[0]}'

    wrapper = build_async_cache_decorator(
        func,
        key_func=key_func,
        getter=getter,
        setter=setter,
        cache_errors=False,
        feature='perf.cached_test',
        is_cached=is_cache_hit_not_none,
    )

    async def _exercise():
        first = await wrapper(4)
        second = await wrapper(4)
        return first, second

    first, second = _run(_exercise())
    assert first == 5
    assert second == 5
    assert calls == [4]


def test_build_async_cache_decorator_rejects_sync():
    async def getter(_key):
        return None

    async def setter(_key, _value):
        return None

    def sync_func(value):
        return value

    wrapper = build_async_cache_decorator(
        sync_func,
        key_func=None,
        getter=getter,
        setter=setter,
        cache_errors=False,
        feature='perf.cached_test',
        is_cached=is_cache_hit_not_none,
    )

    with pytest.raises(TypeError):
        wrapper(1)


def test_is_result_instance_handles_errors(monkeypatch):
    def _boom(_value):
        raise RuntimeError('boom')

    monkeypatch.setattr(kernel_module, 'is_result_instance', _boom)
    assert kernel_module._is_result_instance(object()) is False


def test_normalize_call_args_signature_error(monkeypatch):
    def _boom(_func):
        raise TypeError('boom')

    monkeypatch.setattr(kernel_module.inspect, 'signature', _boom)
    args, kwargs = kernel_module._normalize_call_args(object(), (1, 2), {'a': 1})
    assert args == (1, 2)
    assert kwargs == {'a': 1}


def test_normalize_call_args_bind_error():
    def func(value):
        return value

    args, kwargs = kernel_module._normalize_call_args(func, (1, 2), {})
    assert args == (1, 2)
    assert kwargs == {}


def test_normalize_call_args_variadic():
    def func(first, *args, flag, **extras):
        return (first, args, flag, extras)

    args, kwargs = kernel_module._normalize_call_args(
        func,
        (1, 2, 3),
        {'flag': 'ok', 'extra': 4},
    )
    assert args == (1, 2, 3)
    assert kwargs == {'flag': 'ok', 'extra': 4}


def test_normalize_call_args_skips_missing_bound():
    def func(first, second=2):
        return (first, second)

    args, kwargs = kernel_module._normalize_call_args(func, (1,), {})
    assert args == (1,)
    assert kwargs == {}
