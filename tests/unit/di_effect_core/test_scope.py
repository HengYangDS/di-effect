"""Tests for ScopeManager."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
import threading
from typing import NoReturn

import pytest

import di_effect_core.scope.runtime.active as scope_active_module
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.scope import InvalidScopeError
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.runtime.cleanup import dispose_scope_instance

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    def __init__(self) -> None:
        self.value = object()


class Closable:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


class ExitResource:
    def __init__(self) -> None:
        self.closed = False

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.closed = True


class ExitError:
    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        raise RuntimeError('boom')


class CloseError:
    def close(self) -> NoReturn:
        raise RuntimeError('boom')


# ============================================================================
# Tests
# ============================================================================


def test_contextvars_available() -> None:
    var = contextvars.ContextVar('scope_test')
    token = var.set('value')
    try:
        assert var.get() == 'value'
    finally:
        var.reset(token)


def test_request_scope_isolated() -> None:
    scope = ScopeManager(0)
    reg = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    key = TypeKey(Service)

    with ScopeManager.enter_scope():
        first = scope.get_instance(key, reg, Service)
        second = scope.get_instance(key, reg, Service)
        assert first is second

    with ScopeManager.enter_scope():
        third = scope.get_instance(key, reg, Service)
        assert third is not first


def test_session_scope_shared() -> None:
    scope = ScopeManager(0)
    reg = Registration(factory=Service, scope=Scope.SESSION, version=0)
    key = TypeKey(Service)

    with ScopeManager.enter_session():
        first = scope.get_instance(key, reg, Service)
        second = scope.get_instance(key, reg, Service)
        assert first is second

    ScopeManager.clear_session()
    with ScopeManager.enter_session():
        third = scope.get_instance(key, reg, Service)
        assert third is not first


def test_scope_cleanup_calls_close() -> None:
    scope = ScopeManager(0)
    reg = Registration(factory=Closable, scope=Scope.REQUEST, version=0)
    key = TypeKey(Closable)

    with ScopeManager.enter_scope():
        instance = scope.get_instance(key, reg, Closable)
        assert instance.closed is False

    assert instance.closed is True


def test_request_scope_bindings_available() -> None:
    value = object()
    with ScopeManager.enter_scope(config=value):
        current = ScopeManager.current()
        assert current is not None
        assert current.get(NameKey('config')) is value


def test_enter_scope_without_current_scope_dispose() -> None:
    with ScopeManager.enter_scope():
        scope_active_module.REQUEST_SCOPE_CONTEXT_VAR.set(None)


def test_enter_session_without_current_scope_dispose() -> None:
    with ScopeManager.enter_session():
        scope_active_module.SESSION_SCOPE_BINDING_VAR.set(None)


def test_session_scope_bindings_available() -> None:
    value = object()
    with ScopeManager.enter_session(user=value):
        current = ScopeManager.current_session()
        assert current is not None
        assert current.get(NameKey('user')) is value


def test_scope_context_parent_lookup() -> None:
    value = object()
    with ScopeManager.enter_scope(config=value), ScopeManager.enter_scope():
        current = ScopeManager.current()
        assert current is not None
        assert current.get(NameKey('config')) is value


def test_scope_version_assert_and_update() -> None:
    scope = ScopeManager(1)
    scope.assert_version(1)
    with pytest.raises(ContractError):
        scope.assert_version(2)

    with ScopeManager.enter_scope(), pytest.raises(ContractError):
        scope.update_version(2)

    scope.update_version(2)
    scope.update_version(2)


def test_scope_set_instance_requires_active_scope() -> None:
    with pytest.raises(InvalidScopeError):
        ScopeManager.set_request_instance(NameKey('missing'), object())
    with pytest.raises(InvalidScopeError):
        ScopeManager.set_session_instance(NameKey('missing'), object())
    assert ScopeManager.get_request_instance(NameKey('missing')) is None
    assert ScopeManager.get_session_instance(NameKey('missing')) is None


def test_scope_unknown_scope_raises() -> None:
    scope = ScopeManager(0)
    reg = Registration(factory=Service, scope=object(), version=0)
    with pytest.raises(InvalidScopeError):
        scope.get_instance(TypeKey(Service), reg, Service)


def test_scope_get_instance_requires_active_scope() -> None:
    scope = ScopeManager(0)
    reg_request = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    reg_session = Registration(factory=Service, scope=Scope.SESSION, version=0)
    key = TypeKey(Service)
    created = []

    def factory() -> object:
        created.append(True)
        return Service()

    with pytest.raises(InvalidScopeError):
        scope.get_instance(key, reg_request, factory)
    with pytest.raises(InvalidScopeError):
        scope.get_instance(key, reg_session, factory)
    assert created == []


def test_scope_singleton_with_lock() -> None:
    scope = ScopeManager(0, lock=threading.RLock())
    reg = Registration(factory=Service, scope=Scope.SINGLETON, version=0)
    key = TypeKey(Service)

    first = scope.get_instance(key, reg, Service)
    second = scope.get_instance(key, reg, Service)
    assert first is second


def test_scope_request_and_session_with_lock() -> None:
    key = TypeKey(Service)

    scope = ScopeManager(0, lock=threading.RLock())
    reg_request = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    with ScopeManager.enter_scope():
        first = scope.get_instance(key, reg_request, Service)
        second = scope.get_instance(key, reg_request, Service)
        assert first is second

    reg_session = Registration(factory=Service, scope=Scope.SESSION, version=0)
    with ScopeManager.enter_session():
        first = scope.get_instance(key, reg_session, Service)
        second = scope.get_instance(key, reg_session, Service)
        assert first is second


def test_scope_clear_session_disposes_current() -> None:
    class ClosableSession:
        def __init__(self) -> None:
            self.closed = False

        def close(self) -> None:
            self.closed = True

    with ScopeManager.enter_session():
        instance = ClosableSession()
        ScopeManager.set_session_instance(NameKey('session'), instance)
        ScopeManager.clear_session()
        assert instance.closed is True


def test_scope_clear_session_token_disposes_instances() -> None:
    token = ScopeManager.new_session()
    instance = Closable()

    with ScopeManager.bind_session(token):
        ScopeManager.set_session_instance(NameKey('session'), instance)

    ScopeManager.clear_session(token)
    assert instance.closed is True


def test_scope_dispose_exit_and_close_errors() -> None:
    with ScopeManager.enter_scope():
        resource = ExitResource()
        ScopeManager.set_request_instance(NameKey('resource'), resource)
    assert resource.closed is True

    with pytest.raises(ContractError), ScopeManager.enter_scope():
        ScopeManager.set_request_instance(NameKey('resource'), ExitError())

    with pytest.raises(ContractError):
        dispose_scope_instance(CloseError())


def test_scope_singleton_lock_short_circuit() -> None:
    key = TypeKey(Service)
    instance = Service()

    scope = ScopeManager(0)

    class FakeLock:
        def __enter__(self) -> object:
            scope._singletons = scope._singletons.set(key, instance)
            return self

        def __exit__(self, *_args: object) -> object:
            return None

    scope._lock = FakeLock()
    reg = Registration(factory=Service, scope=Scope.SINGLETON, version=0)
    result = scope.get_instance(key, reg, lambda: (_ for _ in ()).throw(RuntimeError('boom')))
    assert result is instance


def test_scope_request_lock_short_circuit() -> None:
    key = TypeKey(Service)
    instance = Service()

    scope = ScopeManager(0)

    class FakeLock:
        def __enter__(self) -> object:
            ScopeManager.set_request_instance(key, instance)
            return self

        def __exit__(self, *_args: object) -> object:
            return None

    scope._lock = FakeLock()
    reg = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    with ScopeManager.enter_scope():
        result = scope.get_instance(key, reg, lambda: (_ for _ in ()).throw(RuntimeError('boom')))
        assert result is instance


def test_scope_session_lock_short_circuit() -> None:
    key = TypeKey(Service)
    instance = Service()

    scope = ScopeManager(0)

    class FakeLock:
        def __enter__(self) -> object:
            ScopeManager.set_session_instance(key, instance)
            return self

        def __exit__(self, *_args: object) -> object:
            return None

    scope._lock = FakeLock()
    reg = Registration(factory=Service, scope=Scope.SESSION, version=0)
    with ScopeManager.enter_session():
        result = scope.get_instance(key, reg, lambda: (_ for _ in ()).throw(RuntimeError('boom')))
        assert result is instance


@pytest.mark.asyncio
async def test_scope_get_instance_async_for_scopes() -> None:
    lock = asyncio.Lock()
    scope = ScopeManager(0, lock=lock)
    key = TypeKey(Service)

    async def create_service() -> object:
        return Service()

    reg_singleton = Registration(factory=Service, scope=Scope.SINGLETON, version=0)
    first = await scope.get_instance_async(key, reg_singleton, create_service)
    second = await scope.get_instance_async(key, reg_singleton, create_service)
    assert first is second

    reg_transient = Registration(factory=Service, scope=Scope.TRANSIENT, version=0)
    fresh = await scope.get_instance_async(key, reg_transient, create_service)
    assert fresh is not first

    reg_request = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    with ScopeManager.enter_scope():
        first = await scope.get_instance_async(key, reg_request, create_service)
        second = await scope.get_instance_async(key, reg_request, create_service)
        assert first is second

    reg_session = Registration(factory=Service, scope=Scope.SESSION, version=0)
    with ScopeManager.enter_session():
        first = await scope.get_instance_async(key, reg_session, create_service)
        second = await scope.get_instance_async(key, reg_session, create_service)
        assert first is second


@pytest.mark.asyncio
async def test_scope_get_instance_async_without_lock() -> None:
    scope = ScopeManager(0, lock=None)
    key = TypeKey(Service)

    async def create_service() -> object:
        return Service()

    reg_singleton = Registration(factory=Service, scope=Scope.SINGLETON, version=0)
    first = await scope.get_instance_async(key, reg_singleton, create_service)
    second = await scope.get_instance_async(key, reg_singleton, create_service)
    assert first is second

    reg_request = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    with ScopeManager.enter_scope():
        first = await scope.get_instance_async(key, reg_request, create_service)
        second = await scope.get_instance_async(key, reg_request, create_service)
        assert first is second

    reg_session = Registration(factory=Service, scope=Scope.SESSION, version=0)
    with ScopeManager.enter_session():
        first = await scope.get_instance_async(key, reg_session, create_service)
        second = await scope.get_instance_async(key, reg_session, create_service)
        assert first is second


@pytest.mark.asyncio
async def test_scope_get_instance_async_requires_active_scope() -> None:
    scope = ScopeManager(0)
    reg_request = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    reg_session = Registration(factory=Service, scope=Scope.SESSION, version=0)
    key = TypeKey(Service)
    created = []

    async def create_instance() -> object:
        created.append(True)
        return Service()

    with pytest.raises(InvalidScopeError):
        await scope.get_instance_async(key, reg_request, create_instance)
    with pytest.raises(InvalidScopeError):
        await scope.get_instance_async(key, reg_session, create_instance)
    assert created == []


@pytest.mark.asyncio
async def test_scope_get_instance_async_lock_short_circuit() -> None:
    key = TypeKey(Service)
    instance = Service()

    scope = ScopeManager(0)

    class AsyncLock:
        async def __aenter__(self) -> object:
            scope._singletons = scope._singletons.set(key, instance)
            return self

        async def __aexit__(self, *_args: object) -> object:
            return None

    scope._lock = AsyncLock()
    reg = Registration(factory=Service, scope=Scope.SINGLETON, version=0)

    async def create_instance() -> NoReturn:
        raise RuntimeError('boom')

    result = await scope.get_instance_async(key, reg, create_instance)
    assert result is instance


@pytest.mark.asyncio
async def test_scope_get_instance_async_request_lock_short_circuit() -> None:
    key = TypeKey(Service)
    instance = Service()
    scope = ScopeManager(0)

    class AsyncLock:
        async def __aenter__(self) -> object:
            ScopeManager.set_request_instance(key, instance)
            return self

        async def __aexit__(self, *_args: object) -> object:
            return None

    scope._lock = AsyncLock()
    reg = Registration(factory=Service, scope=Scope.REQUEST, version=0)

    async def create_instance() -> NoReturn:
        raise RuntimeError('boom')

    with ScopeManager.enter_scope():
        result = await scope.get_instance_async(key, reg, create_instance)
        assert result is instance


@pytest.mark.asyncio
async def test_scope_get_instance_async_session_lock_short_circuit() -> None:
    key = TypeKey(Service)
    instance = Service()
    scope = ScopeManager(0)

    class AsyncLock:
        async def __aenter__(self) -> object:
            ScopeManager.set_session_instance(key, instance)
            return self

        async def __aexit__(self, *_args: object) -> object:
            return None

    scope._lock = AsyncLock()
    reg = Registration(factory=Service, scope=Scope.SESSION, version=0)

    async def create_instance() -> NoReturn:
        raise RuntimeError('boom')

    with ScopeManager.enter_session():
        result = await scope.get_instance_async(key, reg, create_instance)
        assert result is instance


@pytest.mark.asyncio
async def test_scope_get_instance_async_unknown_scope() -> None:
    scope = ScopeManager(0)
    reg = Registration(factory=Service, scope=object(), version=0)
    key = TypeKey(Service)

    async def create_instance() -> object:
        return Service()

    with pytest.raises(InvalidScopeError):
        await scope.get_instance_async(key, reg, create_instance)
