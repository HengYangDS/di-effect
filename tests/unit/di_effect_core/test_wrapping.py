"""Tests for di_effect_core.runtime.wrapping helpers."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import functools

import pytest

import di_effect_core.runtime.wrapping as wrapping_module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_wraps_falls_back_without_makefun(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingMakefun:
        available = False

    monkeypatch.setattr(wrapping_module, '_MAKEFUN', MissingMakefun())

    class MissingWrapt:
        available = False

    monkeypatch.setattr(wrapping_module, '_WRAPT', MissingWrapt())

    def target(value: object) -> object:
        return value + 1

    @wrapping_module.wraps(target)
    def wrapper(value: object) -> object:
        return target(value)

    assert wrapper(1) == 2
    assert wrapper.__wrapped__ is target


def test_wraps_uses_makefun_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyMakefun:
        def wraps(self, fn: object, **_kwargs: object) -> object:
            def decorator(wrapper: object) -> object:
                wrapper.__wrapped__ = fn
                wrapper.__makefun__ = True
                return wrapper

            return decorator

    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return DummyMakefun()

    monkeypatch.setattr(wrapping_module, '_MAKEFUN', DummyOptional())

    def target(value: object) -> object:
        return value * 2

    @wrapping_module.wraps(target)
    def wrapper(value: object) -> object:
        return target(value)

    assert wrapper(2) == 4
    assert wrapper.__wrapped__ is target
    assert getattr(wrapper, '__makefun__', False) is True


def test_wraps_uses_wrapt_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    def function_wrapper(wrapped: object, wrapper: object) -> object:
        def _wrapped(*args: object, **kwargs: object) -> object:
            return wrapper(wrapped, None, args, kwargs)

        _wrapped.__wrapt__ = True
        return _wrapped

    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return TestNamespace(FunctionWrapper=function_wrapper)

    class MissingMakefun:
        available = False

    monkeypatch.setattr(wrapping_module, '_MAKEFUN', MissingMakefun())
    monkeypatch.setattr(wrapping_module, '_WRAPT', DummyOptional())

    def target(value: object) -> object:
        return value + 3

    @wrapping_module.wraps(target)
    def wrapper(value: object) -> object:
        return target(value)

    assert wrapper(1) == 4
    assert wrapper.__wrapped__ is target
    assert getattr(wrapper, '__wrapt__', False) is True


def test_wraps_wrapt_passes_instance_and_updates(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()

    def function_wrapper(wrapped: object, wrapper: object) -> object:
        def _wrapped(*args: object, **kwargs: object) -> object:
            return wrapper(wrapped, sentinel, args, kwargs)

        return _wrapped

    class DummyOptional:
        available = True

        def require(self, _feature: object) -> object:
            return TestNamespace(FunctionWrapper=function_wrapper)

    class MissingMakefun:
        available = False

    monkeypatch.setattr(wrapping_module, '_MAKEFUN', MissingMakefun())
    monkeypatch.setattr(wrapping_module, '_WRAPT', DummyOptional())

    def target(value: object) -> object:
        return value + 1

    @wrapping_module.wraps(target, assigned=('__name__',), updated=())
    def wrapper(instance: object, value: object) -> object:
        assert instance is sentinel
        return target(value) + 1

    assert wrapper(1) == 3


def test_wraps_prefers_makefun_over_wrapt(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyMakefun:
        def wraps(self, fn: object, **_kwargs: object) -> object:
            def decorator(wrapper: object) -> object:
                wrapper.__wrapped__ = fn
                wrapper.__makefun__ = True
                return wrapper

            return decorator

    def function_wrapper(wrapped: object, wrapper: object) -> object:
        def _wrapped(*args: object, **kwargs: object) -> object:
            return wrapper(wrapped, None, args, kwargs)

        _wrapped.__wrapt__ = True
        return _wrapped

    class DummyMakefunOptional:
        available = True

        def require(self, _feature: object) -> object:
            return DummyMakefun()

    class DummyWraptOptional:
        available = True

        def require(self, _feature: object) -> object:
            return TestNamespace(FunctionWrapper=function_wrapper)

    monkeypatch.setattr(wrapping_module, '_MAKEFUN', DummyMakefunOptional())
    monkeypatch.setattr(wrapping_module, '_WRAPT', DummyWraptOptional())

    def target(value: object) -> object:
        return value + 5

    @wrapping_module.wraps(target)
    def wrapper(value: object) -> object:
        return target(value)

    assert wrapper(1) == 6
    assert wrapper.__wrapped__ is target
    assert getattr(wrapper, '__makefun__', False) is True
    assert getattr(wrapper, '__wrapt__', False) is False


def test_is_async_callable_sync_and_async() -> None:
    def sync(value: object) -> object:
        return value

    async def async_fn(value: object) -> object:
        return value

    assert wrapping_module.is_async_callable(sync) is False
    assert wrapping_module.is_async_callable(async_fn) is True


def test_is_async_callable_handles_partial_and_callable_object() -> None:
    async def async_fn(value: object) -> object:
        return value

    partial = functools.partial(async_fn, 1)
    assert wrapping_module.is_async_callable(partial) is True

    class AsyncCallable:
        async def __call__(self, value: object) -> object:
            return value

    assert wrapping_module.is_async_callable(AsyncCallable()) is True


def test_is_async_callable_handles_unwrap_error() -> None:
    class BadWrapped:
        def __init__(self) -> None:
            self.__wrapped__ = self

    assert wrapping_module.is_async_callable(BadWrapped()) is False


def test_wraps_async_or_sync_dispatches() -> None:
    def sync_target(value: object) -> object:
        return value + 1

    async def async_target(value: object) -> object:
        return value + 1

    def sync_handler(value: object) -> object:
        return ('sync', sync_target(value))

    async def async_handler(value: object) -> object:
        return ('async', await async_target(value))

    wrapped_sync = wrapping_module.wraps_async_or_sync(
        sync_target,
        async_handler=async_handler,
        sync_handler=sync_handler,
        feature='test.wraps_async_or_sync',
    )
    assert wrapped_sync(1) == ('sync', 2)
    assert wrapped_sync.__wrapped__ is sync_target

    wrapped_async = wrapping_module.wraps_async_or_sync(
        async_target,
        async_handler=async_handler,
        sync_handler=sync_handler,
        feature='test.wraps_async_or_sync',
    )
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        assert loop.run_until_complete(wrapped_async(1)) == ('async', 2)
    finally:
        loop.close()
        asyncio.set_event_loop(None)
    assert wrapped_async.__wrapped__ is async_target


def test_wraps_async_only() -> None:
    def sync_target(value: object) -> object:
        return value

    async def async_target(value: object) -> object:
        return value + 1

    async def async_handler(value: object) -> object:
        return await async_target(value)

    wrapped_sync = wrapping_module.wraps_async_only(
        sync_target,
        async_handler=async_handler,
        feature='test.wraps_async_only',
        error_message='only async',
    )
    with pytest.raises(TypeError):
        wrapped_sync(1)
    assert wrapped_sync.__wrapped__ is sync_target

    wrapped_async = wrapping_module.wraps_async_only(
        async_target,
        async_handler=async_handler,
        feature='test.wraps_async_only',
        error_message='only async',
    )
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        assert loop.run_until_complete(wrapped_async(1)) == 2
    finally:
        loop.close()
        asyncio.set_event_loop(None)
    assert wrapped_async.__wrapped__ is async_target


def test_wraps_async_only_default_message() -> None:
    async def async_handler(*_args: object, **_kwargs: object) -> None:
        return None

    def sync_target() -> None:
        return None

    wrapped_default = wrapping_module.wraps_async_only(
        sync_target,
        async_handler=async_handler,
    )
    with pytest.raises(TypeError) as exc:
        wrapped_default()
    assert str(exc.value) == 'This decorator only supports async functions'

    wrapped_feature = wrapping_module.wraps_async_only(
        sync_target,
        async_handler=async_handler,
        feature='custom.feature',
    )
    with pytest.raises(TypeError) as exc:
        wrapped_feature()
    assert str(exc.value) == 'custom.feature only supports async functions'
