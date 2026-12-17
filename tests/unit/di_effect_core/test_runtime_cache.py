"""Tests for ``di_effect_core.runtime.cache``."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from collections.abc import Callable
from typing import NoReturn

import pytest

import di_effect_core.runtime.cache as cache_module
from di_effect_core.result.base import Result
from di_effect_core.runtime.cache import CacheInvalidator
from di_effect_core.runtime.cache import _serialize_arg
from di_effect_core.runtime.cache import _should_cache_result
from di_effect_core.runtime.cache import build_async_cache_decorator
from di_effect_core.runtime.cache import build_async_cached_wrapper
from di_effect_core.runtime.cache import cached
from di_effect_core.runtime.cache import is_cache_hit_not_none
from di_effect_core.runtime.cache import make_cache_key
from di_effect_core.runtime.cache import memoize

# ============================================================================
# Private Helpers
# ============================================================================


class _BadPickle:
    def __getstate__(self) -> None:
        raise TypeError("nope")


def asyncio_run(coro: object) -> object:
    runner = getattr(asyncio, "run", None)
    if runner is not None:
        return runner(coro)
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


def test_make_cache_key_and_serialize_fallback() -> None:
    def fn(value: object) -> object:
        return value

    key1 = make_cache_key(fn, (1, "a"), {"b": True})
    key2 = make_cache_key(fn, (1, "a"), {"b": True})
    key3 = make_cache_key(fn, (2,), {})
    assert key1 == key2
    assert key1 != key3

    with pytest.raises(cache_module._UncacheableArgumentError):
        _serialize_arg(_BadPickle())


def test_is_result_instance_handles_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    class BadMeta(type):
        def __instancecheck__(cls, instance: object) -> bool:
            raise RuntimeError("boom")

    class BadResult(metaclass=BadMeta):
        pass

    monkeypatch.setattr(cache_module, "Result", BadResult)
    assert cache_module._is_result_instance(object()) is False


def test_build_sync_cached_wrapper_with_feature() -> None:
    calls = {"count": 0}
    cache = {}

    def getter(key: object) -> object:
        return cache.get(key, cache_module._MISSING)

    def setter(key: object, value: object) -> None:
        cache[key] = value

    def add(value: object) -> object:
        calls["count"] += 1
        return value + 1

    wrapper = cache_module.build_sync_cached_wrapper(
        add,
        cache_module.make_cache_key,
        getter,
        setter,
        cache_errors=False,
        feature="runtime.test",
    )

    assert wrapper(1) == 2
    assert wrapper(1) == 2
    assert calls["count"] == 1


def test_should_cache_result_right_like() -> None:
    class Rightish:
        def __init__(self, is_right: object) -> None:
            self.is_right = is_right

    assert _should_cache_result(Rightish(True), cache_errors=False) is True
    assert _should_cache_result(Rightish(False), cache_errors=False) is False
    assert _should_cache_result(Rightish(False), cache_errors=True) is True


def test_cached_sync_and_error_behavior() -> None:
    calls = {"count": 0}

    @cached(maxsize=10, strategy="lru")
    def add(value: object) -> object:
        calls["count"] += 1
        return value + 1

    assert add(1) == 2
    assert add(1) == 2
    assert calls["count"] == 1
    info = add.cache_info()
    assert info["size"] == 1
    assert info["strategy"] == "lru"

    error_calls = {"count": 0}

    @cached(maxsize=10, strategy="lru", cache_errors=False)
    def fail_once(value: object) -> object:
        error_calls["count"] += 1
        return Result.failure(ValueError("boom"))

    fail_once(1)
    fail_once(1)
    assert error_calls["count"] == 2

    cached_errors = {"count": 0}

    @cached(maxsize=10, strategy="lru", cache_errors=True)
    def fail_cached(value: object) -> object:
        cached_errors["count"] += 1
        return Result.failure(ValueError("boom"))

    fail_cached(1)
    fail_cached(1)
    assert cached_errors["count"] == 1


@pytest.mark.asyncio
async def test_cached_async_and_invalidation() -> None:
    calls = {"count": 0}

    @cached(maxsize=10, strategy="ttl", ttl=1.0)
    async def add_async(value: object) -> object:
        calls["count"] += 1
        return value + 1

    assert await add_async(1) == 2
    assert await add_async(1) == 2
    assert calls["count"] == 1
    async_info = add_async.cache_info()
    assert async_info["size"] == 1
    assert async_info["strategy"] == "ttl"

    invalidator = CacheInvalidator()
    cache_calls = {"count": 0}

    @invalidator.register("users")
    @cached(maxsize=10, strategy="lru")
    def cached_user(value: object) -> object:
        cache_calls["count"] += 1
        return value

    cached_user(1)
    cached_user(1)
    assert cache_calls["count"] == 1

    invalidator.invalidate("users")
    cached_user(1)
    assert cache_calls["count"] == 2


def test_memoize_and_unknown_strategy() -> None:
    calls = {"count": 0}

    @memoize
    def compute(value: object) -> object:
        calls["count"] += 1
        return value * 2

    assert compute(2) == 4
    assert compute(2) == 4
    assert calls["count"] == 1

    with pytest.raises(ValueError):
        cached(strategy="unknown")


@pytest.mark.asyncio
async def test_cached_async_skips_failure_results() -> None:
    calls = {"count": 0}

    @cached(maxsize=10, strategy="lru", cache_errors=False)
    async def fail_async(value: object) -> object:
        calls["count"] += 1
        return Result.failure(ValueError("boom"))

    await fail_async(1)
    await fail_async(1)
    assert calls["count"] == 2


def test_cached_lfu_and_ttl_default() -> None:
    calls = {"count": 0}

    @cached(maxsize=5, strategy="lfu")
    def compute(value: object) -> object:
        calls["count"] += 1
        return value + 1

    assert compute(1) == 2
    assert compute(1) == 2
    assert calls["count"] == 1

    ttl_calls = {"count": 0}

    @cached(maxsize=5, strategy="ttl")
    def compute_ttl(value: object) -> object:
        ttl_calls["count"] += 1
        return value + 1

    assert compute_ttl(1) == 2
    assert compute_ttl(1) == 2
    assert ttl_calls["count"] == 1


def test_build_async_cached_wrapper_caches_result() -> None:
    cache = {}
    calls = []

    async def getter(key: object) -> object:
        return cache.get(key)

    async def setter(key: object, value: object) -> None:
        cache[key] = value

    async def func(value: object) -> object:
        calls.append(value)
        return value * 2

    def key_generator(_func: object, args: object, _kwargs: object) -> str:
        return f"k:{args[0]}"

    wrapper = build_async_cached_wrapper(
        func,
        key_generator,
        getter,
        setter,
        cache_errors=False,
        feature="runtime.cached",
        is_cached=is_cache_hit_not_none,
    )

    async def _exercise() -> object:
        first = await wrapper(3)
        second = await wrapper(3)
        return first, second

    first, second = asyncio_run(_exercise())

    assert first == 6
    assert second == 6
    assert calls == [3]


def test_build_async_cache_decorator_caches_result() -> None:
    cache = {}
    calls = []

    async def getter(key: object) -> object:
        return cache.get(key)

    async def setter(key: object, value: object) -> None:
        cache[key] = value

    async def func(value: object) -> object:
        calls.append(value)
        return value + 1

    def key_func(_func: object, args: object, _kwargs: object) -> str:
        return f"key:{args[0]}"

    wrapper = build_async_cache_decorator(
        func,
        key_func=key_func,
        getter=getter,
        setter=setter,
        cache_errors=False,
        feature="runtime.cached_test",
        is_cached=is_cache_hit_not_none,
    )

    async def _exercise() -> object:
        first = await wrapper(4)
        second = await wrapper(4)
        return first, second

    first, second = asyncio_run(_exercise())
    assert first == 5
    assert second == 5
    assert calls == [4]


def test_build_async_cache_decorator_rejects_sync() -> None:
    async def getter(_key: object) -> None:
        return None

    async def setter(_key: object, _value: object) -> None:
        return None

    def sync_func(value: object) -> object:
        return value

    wrapper = build_async_cache_decorator(
        sync_func,
        key_func=None,
        getter=getter,
        setter=setter,
        cache_errors=False,
        feature="runtime.cached_test",
        is_cached=is_cache_hit_not_none,
    )

    with pytest.raises(TypeError):
        wrapper(1)


def test_is_result_instance_handles_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom(_value: object) -> NoReturn:
        raise RuntimeError("boom")

    monkeypatch.setattr(cache_module, "is_result_instance", _boom)
    assert cache_module._is_result_instance(object()) is False


def test_normalize_call_args_signature_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom(_func: object) -> NoReturn:
        raise TypeError("boom")

    monkeypatch.setattr(cache_module.inspect, "signature", _boom)
    args, kwargs = cache_module._normalize_call_args(object(), (1, 2), {"a": 1})
    assert args == (1, 2)
    assert kwargs == {"a": 1}


def test_normalize_call_args_bind_error() -> None:
    def func(value: object) -> object:
        return value

    args, kwargs = cache_module._normalize_call_args(func, (1, 2), {})
    assert args == (1, 2)
    assert kwargs == {}


def test_normalize_call_args_variadic() -> None:
    def func(first: object, *args: object, flag: object, **extras: object) -> object:
        return (first, args, flag, extras)

    args, kwargs = cache_module._normalize_call_args(
        func,
        (1, 2, 3),
        {"flag": "ok", "extra": 4},
    )
    assert args == (1, 2, 3)
    assert kwargs == {"flag": "ok", "extra": 4}


def test_normalize_call_args_skips_missing_bound() -> None:
    def func(first: object, second: object = 2) -> object:
        return (first, second)

    args, kwargs = cache_module._normalize_call_args(func, (1,), {})
    assert args == (1,)
    assert kwargs == {}


def test_cached_sync_bypasses_cache_for_unserializable_arguments() -> None:
    calls: list[Callable[[], str]] = []

    @cached(maxsize=10, strategy="lru")
    def apply(func: Callable[[], str]) -> str:
        calls.append(func)
        return func()

    assert apply(lambda: "first") == "first"
    assert apply(lambda: "second") == "second"
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_cached_async_bypasses_cache_for_unserializable_arguments() -> None:
    calls: list[Callable[[], str]] = []

    @cached(maxsize=10, strategy="lru")
    async def apply(func: Callable[[], str]) -> str:
        calls.append(func)
        return func()

    assert await apply(lambda: "first") == "first"
    assert await apply(lambda: "second") == "second"
    assert len(calls) == 2
