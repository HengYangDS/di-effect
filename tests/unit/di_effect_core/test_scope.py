"""Tests for ScopeManager."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import NoReturn
from typing import cast

import pytest

import di_effect_core.scope.runtime.active as scope_active_module
from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.resolution.scope import InvalidScopeError
from di_effect_core.injector.variants.core import Injector
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.core import Registry
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.runtime.cleanup import dispose_scope_instance

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

# ============================================================================
# Private Helpers
# ============================================================================


class CachePopulatingLock:
    """Populate the scoped cache at sync or async lock acquisition."""

    def __init__(self, populate: Callable[[], object]) -> None:
        self.populate = populate

    def __enter__(self) -> object:
        self.populate()
        return self

    def __exit__(self, *_args: object) -> object:
        return None

    async def __aenter__(self) -> object:
        self.populate()
        return self

    async def __aexit__(self, *_args: object) -> object:
        return None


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
        raise RuntimeError("boom")


class CloseError:
    def close(self) -> NoReturn:
        raise RuntimeError("boom")


# ============================================================================
# Tests
# ============================================================================


def test_scope_registry_binding_reset_and_explicit_release() -> None:
    registry = Registry()
    key = TypeKey(Service)
    registry.register(key, Service)
    scope = ScopeManager(registry.get_global_version(), registry=registry)
    snapshot = scope.registry_version
    assert snapshot is not None
    original = snapshot.get(key)
    assert original is not None
    instance = scope.get_instance(key, original, original.factory)
    registry.register(key, Service, override=True)
    updated = registry.snapshot().get(key)
    assert updated is not None
    assert scope.get_instance(key, original, original.factory) is instance
    with pytest.raises(ContractError, match="version"):
        scope.get_instance(key, updated, updated.factory)
    with ScopeManager.enter_scope(), pytest.raises(ContractError):
        scope.release()
    with ScopeManager.enter_session(), pytest.raises(ContractError):
        scope.update_version(registry.get_global_version())
    scope.release()
    scope.release()
    with pytest.raises(ContractError, match="released"):
        scope.get_instance(key, original, original.factory)
    scope.update_version(registry.get_global_version())
    assert scope.get_instance(key, updated, updated.factory) is not instance


@pytest.mark.parametrize("lifetime", [Scope.REQUEST, Scope.SESSION])
def test_injector_scope_cleanup_keeps_active_version_custody(lifetime: Scope) -> None:
    injector = ThreadSafeInjector()
    entered, finish = threading.Event(), threading.Event()

    class Resource:
        def close(self) -> None:
            entered.set()
            assert finish.wait(5)

    injector.register(NameKey("resource"), Resource, scope=lifetime)

    def consumer() -> None:
        context = injector.scope if lifetime == Scope.REQUEST else injector.session_scope
        with cast("AbstractContextManager[object]", context()):
            injector.resolve(NameKey("resource"))

    worker = threading.Thread(target=consumer)
    worker.start()
    try:
        assert entered.wait(5)
        with pytest.raises(ContractError, match="active"):
            injector.shutdown()
    finally:
        finish.set()
        worker.join(5)
    assert not worker.is_alive()
    injector.shutdown()


def test_scope_release_disposes_version_owned_singletons() -> None:
    scope = ScopeManager(0)
    registration = Registration(Closable, Scope.SINGLETON, 0)
    instance = scope.get_instance(TypeKey(Closable), registration, Closable)
    assert isinstance(instance, Closable)
    scope.release()
    assert instance.closed


def test_scope_failed_disposal_preserves_binding_until_explicit_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry = Registry()
    resource = Closable()
    failure = CloseError()
    good_key, bad_key = NameKey("a.resource"), NameKey("b.failure")
    registry.register(good_key, lambda: resource)
    registry.register(bad_key, lambda: failure)
    scope = ScopeManager(registry.get_global_version(), registry=registry)
    snapshot = scope.registry_version
    assert snapshot is not None
    for key in (good_key, bad_key):
        registration = snapshot.get(key)
        assert registration is not None
        scope.get_instance(key, registration, registration.factory)
    registry.register(good_key, Closable, override=True)
    with pytest.raises(ContractError, match="Scope cleanup failed"):
        scope.release()
    assert resource.closed
    assert scope.registry_version is snapshot
    monkeypatch.setattr(failure, "close", lambda: None)
    scope.release()
    with pytest.raises(ContractError, match="released"):
        _ = scope.registry_version


def test_same_version_nested_contexts_share_owned_cache_and_user_bindings() -> None:
    registry = Registry()
    registry.register(TypeKey(Service), Service, scope=Scope.REQUEST)
    snapshot = registry.snapshot()
    service = Service()
    parent = ScopeContext().bind_version(snapshot)
    parent = parent.set(TypeKey(Service), service, version_owned=True).set(
        NameKey("user"), "preserved"
    )
    intermediate = ScopeContext(_parent=parent)
    nested = ScopeContext(_parent=intermediate).bind_version(snapshot)
    assert nested.get(TypeKey(Service)) is service
    assert nested.get(NameKey("user")) == "preserved"


@pytest.mark.parametrize("lifetime", [Scope.SINGLETON, Scope.REQUEST, Scope.SESSION])
def test_scope_cached_reads_preserve_lock_free_contract(lifetime: Scope) -> None:
    class CountingLock:
        entries = 0

        def __enter__(self) -> object:
            self.entries += 1
            return self

        def __exit__(self, *_args: object) -> None:
            return None

    lock = CountingLock()
    scope = ScopeManager(0, lock=lock)
    key = TypeKey(Service)
    registration = Registration(Service, lifetime, 0)
    with ScopeManager.enter_scope(), ScopeManager.enter_session():
        instance = scope.get_instance(key, registration, Service)
        entries = lock.entries
        assert scope.get_instance(key, registration, Service) is instance
        assert lock.entries == entries


@pytest.mark.parametrize("transition", ["release", "reset"])
def test_scope_thread_resolution_holds_version_custody(transition: str) -> None:
    registry = Registry()
    key = TypeKey(Service)
    registry.register(key, Service)
    scope = ScopeManager(registry.get_global_version(), registry=registry, lock=threading.RLock())
    snapshot = scope.registry_version
    assert snapshot is not None
    registration = snapshot.get(key)
    assert registration is not None
    entered, finish = threading.Event(), threading.Event()
    result: list[object] = []

    def create() -> Service:
        entered.set()
        assert finish.wait(5)
        return Service()

    worker = threading.Thread(
        target=lambda: result.append(scope.get_instance(key, registration, create))
    )
    worker.start()
    try:
        assert entered.wait(5)
        registry.register(key, Service, override=True)
        with pytest.raises(ContractError, match="active"):
            if transition == "release":
                scope.release()
            else:
                scope.update_version(registry.get_global_version())
    finally:
        finish.set()
        worker.join(5)
    assert not worker.is_alive()
    assert len(result) == 1
    assert scope.registry_version is snapshot
    assert scope.get_instance(key, registration, Service) is result[0]
    scope.release()


@pytest.mark.parametrize("injector_type", [Injector, ThreadSafeInjector])
def test_real_injector_keeps_version_owned_registrations_and_aliases(
    injector_type: type[Injector],
) -> None:
    registry = Registry()
    key, alias = TypeKey(Service), NameKey("service.alias")
    registry.register(key, Service)
    registry.alias(alias, key)
    injector = injector_type(registry=registry)
    instance = injector.resolve(alias)

    def compute(service: Inject[Service]) -> Result[Exception, Service]:
        return Result.success(service)

    computation = Computation.from_function(compute)
    plan = injector.compile_spec(computation)
    registry.unregister(key)
    replacement = Injector(registry=registry)
    assert injector.resolve(alias) is instance
    assert injector.run_plan(plan).unwrap() is instance
    assert injector.run(computation).unwrap() is instance
    with pytest.raises(DependencyNotFoundError):
        replacement.resolve(alias)
    injector.shutdown()
    registry.release_version()
    assert registry.retained_versions == (registry.get_global_version(),)


def test_contextvars_available() -> None:
    var = contextvars.ContextVar("scope_test")
    token = var.set("value")
    try:
        assert var.get() == "value"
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
        assert isinstance(instance, Closable)
        assert instance.closed is False

    assert instance.closed is True


@pytest.mark.parametrize("lifetime", [Scope.SINGLETON, Scope.REQUEST, Scope.SESSION])
@pytest.mark.parametrize("fails", [False, True])
def test_scope_disposes_each_resource_identity_once(lifetime: Scope, *, fails: bool) -> None:
    scope = ScopeManager(0)
    calls: list[object] = []

    class Resource(list[object]):
        def close(self) -> None:
            calls.append(self)
            if self is shared and fails:
                raise RuntimeError("retry required")

    shared, distinct = Resource(), Resource()
    registration = Registration(factory=Resource, scope=lifetime, version=0)

    def consume() -> None:
        with ScopeManager.enter_scope(), ScopeManager.enter_session():
            for key, resource in (("a", shared), ("b", shared), ("c", distinct)):
                instance = scope.get_instance(NameKey(key), registration, lambda r=resource: r)
                assert instance is resource
        if lifetime == Scope.SINGLETON:
            scope.release()

    if fails:
        with pytest.raises(ContractError, match=r"failed for 1 instance\(s\)"):
            consume()
    else:
        consume()
    assert len(calls) == 2
    assert sum(resource is shared for resource in calls) == 1
    assert sum(resource is distinct for resource in calls) == 1


def test_request_scope_bindings_available() -> None:
    value = object()
    with ScopeManager.enter_scope(config=value):
        current = ScopeManager.current()
        assert current is not None
        assert current.get(NameKey("config")) is value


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
        assert current.get(NameKey("user")) is value


def test_scope_context_parent_lookup() -> None:
    value = object()
    with ScopeManager.enter_scope(config=value), ScopeManager.enter_scope():
        current = ScopeManager.current()
        assert current is not None
        assert current.get(NameKey("config")) is value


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
        ScopeManager.set_request_instance(NameKey("missing"), object())
    with pytest.raises(InvalidScopeError):
        ScopeManager.set_session_instance(NameKey("missing"), object())
    assert ScopeManager.get_request_instance(NameKey("missing")) is None
    assert ScopeManager.get_session_instance(NameKey("missing")) is None


def test_scope_unknown_scope_raises() -> None:
    scope = ScopeManager(0)
    reg = Registration(factory=Service, scope=cast("Scope", object()), version=0)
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
    for lifetime, enter_context in (
        (Scope.REQUEST, ScopeManager.enter_scope),
        (Scope.SESSION, ScopeManager.enter_session),
    ):
        registration = Registration(factory=Service, scope=lifetime, version=0)
        with enter_context():
            first = scope.get_instance(key, registration, Service)
            second = scope.get_instance(key, registration, Service)
            assert first is second


def test_scope_clear_session_disposes_current() -> None:
    class ClosableSession:
        def __init__(self) -> None:
            self.closed = False

        def close(self) -> None:
            self.closed = True

    with ScopeManager.enter_session():
        instance = ClosableSession()
        ScopeManager.set_session_instance(NameKey("session"), instance)
        ScopeManager.clear_session()
        assert instance.closed is True


def test_scope_clear_session_token_disposes_instances() -> None:
    token = ScopeManager.new_session()
    instance = Closable()

    with ScopeManager.bind_session(token):
        ScopeManager.set_session_instance(NameKey("session"), instance)

    ScopeManager.clear_session(token)
    assert instance.closed is True


def test_scope_dispose_exit_and_close_errors() -> None:
    with ScopeManager.enter_scope():
        resource = ExitResource()
        ScopeManager.set_request_instance(NameKey("resource"), resource)
    assert resource.closed is True

    with pytest.raises(ContractError), ScopeManager.enter_scope():
        ScopeManager.set_request_instance(NameKey("resource"), ExitError())

    with pytest.raises(ContractError):
        dispose_scope_instance(CloseError())


@pytest.mark.parametrize("lifetime", [Scope.SINGLETON, Scope.REQUEST, Scope.SESSION])
def test_scope_lock_short_circuit(lifetime: Scope) -> None:
    key, instance = TypeKey(Service), Service()
    scope = ScopeManager(0)

    def populate() -> None:
        if lifetime == Scope.SINGLETON:
            scope._singletons = scope._singletons.set(key, instance)
        elif lifetime == Scope.REQUEST:
            ScopeManager.set_request_instance(key, instance)
        else:
            ScopeManager.set_session_instance(key, instance)

    scope._lock = CachePopulatingLock(populate)
    registration = Registration(factory=Service, scope=lifetime, version=0)
    with ScopeManager.enter_scope(), ScopeManager.enter_session():
        result = scope.get_instance(
            key, registration, lambda: (_ for _ in ()).throw(RuntimeError("boom"))
        )
        assert result is instance


@pytest.mark.asyncio
@pytest.mark.parametrize("locked", [False, True])
async def test_scope_get_instance_async_for_scopes(*, locked: bool) -> None:
    scope = ScopeManager(0, lock=asyncio.Lock() if locked else None)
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

    for lifetime, enter_context in (
        (Scope.REQUEST, ScopeManager.enter_scope),
        (Scope.SESSION, ScopeManager.enter_session),
    ):
        registration = Registration(factory=Service, scope=lifetime, version=0)
        with enter_context():
            first = await scope.get_instance_async(key, registration, create_service)
            second = await scope.get_instance_async(key, registration, create_service)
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
@pytest.mark.parametrize("lifetime", [Scope.SINGLETON, Scope.REQUEST, Scope.SESSION])
async def test_scope_get_instance_async_lock_short_circuit(lifetime: Scope) -> None:
    key, instance = TypeKey(Service), Service()
    scope = ScopeManager(0)

    def populate() -> None:
        if lifetime == Scope.SINGLETON:
            scope._singletons = scope._singletons.set(key, instance)
        elif lifetime == Scope.REQUEST:
            ScopeManager.set_request_instance(key, instance)
        else:
            ScopeManager.set_session_instance(key, instance)

    scope._lock = CachePopulatingLock(populate)
    registration = Registration(factory=Service, scope=lifetime, version=0)

    async def create_instance() -> NoReturn:
        raise RuntimeError("boom")

    with ScopeManager.enter_scope(), ScopeManager.enter_session():
        result = await scope.get_instance_async(key, registration, create_instance)
        assert result is instance


@pytest.mark.asyncio
async def test_scope_get_instance_async_unknown_scope() -> None:
    scope = ScopeManager(0)
    reg = Registration(factory=Service, scope=cast("Scope", object()), version=0)
    key = TypeKey(Service)

    async def create_instance() -> object:
        return Service()

    with pytest.raises(InvalidScopeError):
        await scope.get_instance_async(key, reg, create_instance)
