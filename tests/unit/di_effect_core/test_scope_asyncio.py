"""Tests for ``di_effect_core.scope.asyncio``."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import threading
from collections.abc import AsyncIterator
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractAsyncContextManager
from contextlib import AbstractContextManager
from contextlib import AsyncExitStack
from contextlib import ExitStack
from contextlib import asynccontextmanager
from typing import assert_type
from typing import cast

import pytest

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.core import Registry
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.manager import SessionToken

# ============================================================================
# Private Helpers
# ============================================================================


async def _resolve_injector(injector: Injector | AsyncInjector, key: NameKey) -> object:
    """Resolve through the selected injector without changing its synchronous boundary."""
    if isinstance(injector, AsyncInjector):
        return await injector.resolve(key)
    return injector.resolve(key)


@asynccontextmanager
async def _pending_scope_tasks() -> AsyncIterator[list[asyncio.Task[object]]]:
    """Cancel and await only this journey's tasks before releasing its scope."""
    tasks: list[asyncio.Task[object]] = []
    try:
        yield tasks
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("injector_type", [Injector, ThreadSafeInjector, AsyncInjector])
async def test_public_registration_preserves_inputs_and_scope_contracts(
    injector_type: type[Injector] | type[AsyncInjector],
) -> None:
    injector = injector_type()

    class Service:
        pass

    registered: type[Service] = injector.register(Service, scope=Scope.REQUEST)
    assert registered is Service
    key = TypeKey(Service)
    registered_key = injector.register(key, Service, scope=Scope.REQUEST, override=True)
    assert_type(registered_key, TypeKey)
    assert registered_key is key

    @injector.register(scope=Scope.SESSION)
    class SessionService:
        pass

    if isinstance(injector, AsyncInjector):
        async with injector.scope():
            assert isinstance(await injector.resolve(Service), Service)
        async with injector.session_scope():
            assert isinstance(await injector.resolve(SessionService), SessionService)
    else:
        with injector.scope():
            assert isinstance(injector.resolve(Service), Service)
        with injector.session_scope():
            assert isinstance(injector.resolve(SessionService), SessionService)
    injector.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("injector_type", [Injector, ThreadSafeInjector, AsyncInjector])
@pytest.mark.parametrize("context", [ScopeManager.enter_scope, ScopeManager.enter_session])
@pytest.mark.parametrize("operation", ["register", "alias"])
async def test_real_injector_refuses_active_version_mutation_without_effects(
    injector_type: type[Injector] | type[AsyncInjector],
    context: Callable[[], AbstractContextManager[object]],
    operation: str,
) -> None:
    injector = injector_type()
    key, alias = NameKey("versioned.service"), NameKey("versioned.alias")
    injector.register(key, lambda: "original")
    original = await _resolve_injector(injector, key)
    snapshot = injector.registry.snapshot()
    with context():
        with pytest.raises(ContractError, match="active"):
            if operation == "register":
                injector.register(key, lambda: "replacement", override=True)
            else:
                injector.alias(alias, key)
        assert injector.registry.snapshot() is snapshot
        assert not injector.registry.has(alias)
        resolved = await _resolve_injector(injector, key)
        assert resolved is original
    injector.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("transition", ["release", "reset"])
@pytest.mark.parametrize("lifetime", [Scope.SINGLETON, Scope.TRANSIENT])
async def test_scope_async_resolution_holds_version_custody(
    transition: str, lifetime: Scope
) -> None:
    registry = Registry()
    key = NameKey("versioned.service")
    registry.register(key, lambda: "original", scope=lifetime)
    scope = ScopeManager(registry.get_global_version(), registry=registry)
    snapshot = scope.registry_version
    assert snapshot is not None
    registration = snapshot.get(key)
    assert registration is not None
    entered, finish = asyncio.Event(), asyncio.Event()

    async def create() -> str:
        entered.set()
        await finish.wait()
        return "original"

    pending = asyncio.create_task(scope.get_instance_async(key, registration, create))
    try:
        await asyncio.wait_for(entered.wait(), 5)
        registry.register(key, lambda: "replacement", override=True)
        with pytest.raises(ContractError, match="active"):
            if transition == "release":
                scope.release()
            else:
                scope.update_version(registry.get_global_version())
    finally:
        finish.set()
        assert await asyncio.wait_for(pending, 5) == "original"
    assert scope.registry_version is snapshot
    scope.release()


@pytest.mark.asyncio
@pytest.mark.parametrize("injector_type", [Injector, ThreadSafeInjector, AsyncInjector])
@pytest.mark.parametrize("lifetime", [Scope.REQUEST, Scope.SESSION])
@pytest.mark.parametrize("depth", [1, 2])
async def test_context_refuses_mixed_versions_and_new_context_isolates_parent_cache(
    injector_type: type[Injector] | type[AsyncInjector], lifetime: Scope, depth: int
) -> None:
    key = NameKey("versioned.service")
    effects: list[str] = []
    if injector_type is AsyncInjector:
        old = AsyncInjector()
        old.register(key, lambda: "original", scope=lifetime)
        new = AsyncInjector()
        new.register(key, lambda: effects.append("replacement") or "replacement", scope=lifetime)
    else:
        synchronous_type = cast("type[Injector]", injector_type)
        registry = Registry()
        registry.register(key, lambda: "original", scope=lifetime)
        old = synchronous_type(registry=registry)
        registry.register(
            key,
            lambda: effects.append("replacement") or "replacement",
            scope=lifetime,
            override=True,
        )
        new = synchronous_type(registry=registry)
    context = ScopeManager.enter_scope if lifetime == Scope.REQUEST else ScopeManager.enter_session
    with context(user="preserved"):
        assert await _resolve_injector(old, key) == "original"
        with pytest.raises(ContractError, match="version"):
            if isinstance(new, AsyncInjector):
                await new.resolve(key)
            else:
                new.resolve(key)
        assert effects == []
        with ExitStack() as contexts:
            for _ in range(depth):
                nested = contexts.enter_context(context())
            assert nested.get(NameKey("user")) == "preserved"
            assert await _resolve_injector(new, key) == "replacement"
        assert effects == ["replacement"]
        assert await _resolve_injector(old, key) == "original"
    old.shutdown()
    new.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("lifetime", [Scope.REQUEST, Scope.SESSION])
async def test_other_task_active_context_holds_injector_version_custody(lifetime: Scope) -> None:
    injector = AsyncInjector()
    entered, finish = asyncio.Event(), asyncio.Event()

    async def consumer() -> None:
        context = cast(
            "AbstractAsyncContextManager[object]",
            injector.scope() if lifetime == Scope.REQUEST else injector.session_scope(),
        )
        async with context:
            entered.set()
            await finish.wait()

    pending = asyncio.create_task(consumer())
    try:
        await asyncio.wait_for(entered.wait(), 5)
        with pytest.raises(ContractError, match="active"):
            injector.shutdown()
    finally:
        finish.set()
        await asyncio.wait_for(pending, 5)
    injector.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("injector_type", [Injector, ThreadSafeInjector, AsyncInjector])
@pytest.mark.parametrize("lifetime", [Scope.REQUEST, Scope.SESSION])
async def test_public_scope_binds_fresh_nested_context_before_yield(
    injector_type: type[Injector] | type[AsyncInjector], lifetime: Scope
) -> None:
    injector = injector_type()
    snapshot = injector.registry.snapshot()
    events: list[EventEnvelope] = []

    def observe(event: EventEnvelope) -> bool:
        if event.name in ("di.scope.enter", "di.scope.exit"):
            with pytest.raises(ContractError, match="active"):
                injector.shutdown()
            events.append(event)
        return True

    injector._hooks.set_sampler(observe)
    async with AsyncExitStack() as contexts:
        for depth in range(2):
            bindings = {"user": "preserved"} if depth == 0 else {}
            context = (
                injector.scope(**bindings)
                if lifetime == Scope.REQUEST
                else injector.session_scope(**bindings)
            )
            if isinstance(injector, AsyncInjector):
                await contexts.enter_async_context(
                    cast("AbstractAsyncContextManager[object]", context)
                )
            else:
                entered = contexts.enter_context(cast("AbstractContextManager[object]", context))
                scope_context = entered.scope if isinstance(entered, SessionToken) else entered
                assert isinstance(scope_context, ScopeContext)
                assert scope_context.registry_version is snapshot
            current = (
                ScopeManager.current()
                if lifetime == Scope.REQUEST
                else ScopeManager.current_session()
            )
            assert current is not None
            assert current.registry_version is snapshot
            assert current.get(NameKey("user")) == "preserved"
    assert [event.name for event in events] == [
        "di.scope.enter",
        "di.scope.enter",
        "di.scope.exit",
        "di.scope.exit",
    ]
    assert all(event.payload["scope"] == lifetime.value for event in events)
    assert events[0].context["scope_id"] == events[-1].context["scope_id"]
    injector.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("lifetime", [Scope.REQUEST, Scope.SESSION])
async def test_async_injector_scope_cleanup_keeps_active_version_custody(
    lifetime: Scope,
) -> None:
    injector = AsyncInjector()
    entered, finish = threading.Event(), threading.Event()

    class Resource:
        def close(self) -> None:
            entered.set()
            assert finish.wait(5)

    def concurrent_shutdown() -> None:
        assert entered.wait(5)
        try:
            with pytest.raises(ContractError, match="active"):
                injector.shutdown()
        finally:
            finish.set()

    injector.register(NameKey("resource"), Resource, scope=lifetime)
    with ThreadPoolExecutor(max_workers=1) as workers:
        pending = workers.submit(concurrent_shutdown)
        try:
            context = cast(
                "AbstractAsyncContextManager[object]",
                injector.scope() if lifetime == Scope.REQUEST else injector.session_scope(),
            )
            async with context:
                await injector.resolve(NameKey("resource"))
            pending.result(timeout=5)
        finally:
            finish.set()
    injector.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("lifetime", list(Scope))
async def test_cancelled_async_factory_releases_custody_before_native_reset(
    lifetime: Scope,
) -> None:
    injector = AsyncInjector()
    entered, finish = asyncio.Event(), asyncio.Event()
    disposed: list[bool] = []
    key = NameKey("cancelled.resource")

    async def factory() -> object:
        entered.set()
        try:
            await finish.wait()
            return object()
        finally:
            disposed.append(True)

    async def consumer() -> None:
        async with cast(
            "AbstractAsyncContextManager[object]",
            injector.session_scope() if lifetime == Scope.SESSION else injector.scope(),
        ):
            await injector.resolve(key)

    injector.register(key, factory, scope=lifetime)
    pending = asyncio.create_task(consumer())
    try:
        await asyncio.wait_for(entered.wait(), 5)
        with pytest.raises(ContractError, match="active"):
            injector.shutdown()
    finally:
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending
    assert disposed == [True]
    replacement = object()
    injector.register(key, lambda: replacement, scope=lifetime, override=True)
    async with cast(
        "AbstractAsyncContextManager[object]",
        injector.session_scope() if lifetime == Scope.SESSION else injector.scope(),
    ):
        assert await injector.resolve(key) is replacement
    injector.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("injector_type", [Injector, ThreadSafeInjector, AsyncInjector])
async def test_failed_injector_shutdown_preserves_snapshot_until_native_retry(
    injector_type: type[Injector] | type[AsyncInjector],
) -> None:
    injector = injector_type()

    class Resource:
        fail = True

        def close(self) -> None:
            if self.fail:
                raise RuntimeError("retry required")

    resource, key = Resource(), NameKey("failed.resource")
    injector.register(key, lambda: resource)
    resolved = await _resolve_injector(injector, key)
    assert resolved is resource
    injector.registry.register(key, object, override=True)
    with pytest.raises(ContractError, match="Scope cleanup failed"):
        injector.shutdown()
    resolved = await _resolve_injector(injector, key)
    assert resolved is resource
    resource.fail = False
    injector.shutdown()
    injector.registry.release_version()
    assert injector.registry.retained_versions == (injector.registry.get_global_version(),)


@pytest.mark.asyncio
async def test_async_injector_keeps_bound_version_after_registry_replacement() -> None:
    injector = AsyncInjector()
    key = NameKey("versioned.service")
    injector.register(key, lambda: "original")
    original = await injector.resolve(key)
    injector.registry.register(key, lambda: "replacement", override=True)
    assert await injector.resolve(key) is original
    injector.register(key, lambda: "reset", override=True)
    assert await injector.resolve(key) == "reset"
    injector.shutdown()
    injector.registry.release_version()
    assert injector.registry.retained_versions == (injector.registry.get_global_version(),)


@pytest.mark.asyncio
@pytest.mark.parametrize("lifetime", [Scope.SINGLETON, Scope.REQUEST, Scope.SESSION])
@pytest.mark.parametrize("locked", [False, True])
async def test_cancelled_scope_waiter_preserves_shared_creation(
    lifetime: Scope, *, locked: bool
) -> None:
    scope = ScopeManager(0, lock=asyncio.Lock() if locked else None)
    key, instance = NameKey("shared-creation"), object()
    registration = Registration(factory=object, scope=lifetime, version=0)
    started, finish = asyncio.Event(), asyncio.Event()
    calls = 0

    async def create_instance() -> object:
        nonlocal calls
        calls += 1
        started.set()
        await finish.wait()
        return instance

    async def resolve(entered: asyncio.Event) -> object:
        entered.set()
        return await scope.get_instance_async(key, registration, create_instance)

    with ScopeManager.enter_scope(), ScopeManager.enter_session():
        async with _pending_scope_tasks() as tasks:
            creator = asyncio.create_task(
                scope.get_instance_async(key, registration, create_instance)
            )
            cancelled_entered, observer_entered = asyncio.Event(), asyncio.Event()
            tasks.append(creator)
            try:
                async with asyncio.timeout(5):
                    await started.wait()
                    cancelled = asyncio.create_task(resolve(cancelled_entered))
                    observer = asyncio.create_task(resolve(observer_entered))
                    tasks.extend((cancelled, observer))
                    await cancelled_entered.wait()
                    await observer_entered.wait()
                    cancelled.cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await cancelled
                    finish.set()
                    results = await asyncio.gather(creator, observer)
                    assert all(result is instance for result in results)
                    assert calls == 1
            finally:
                finish.set()


@pytest.mark.asyncio
@pytest.mark.parametrize("lifetime", [Scope.SINGLETON, Scope.REQUEST, Scope.SESSION])
@pytest.mark.parametrize("locked", [False, True])
@pytest.mark.parametrize("outcome", ["failure", "cancellation"])
async def test_scope_creator_failure_propagates_and_allows_fresh_resolution(
    lifetime: Scope, outcome: str, *, locked: bool
) -> None:
    scope = ScopeManager(0, lock=asyncio.Lock() if locked else None)
    key = NameKey("creator-recovery")
    registration = Registration(factory=object, scope=lifetime, version=0)
    started, finish, observer_entered = asyncio.Event(), asyncio.Event(), asyncio.Event()
    failure = RuntimeError("factory failed")
    calls = 0

    async def create_instance() -> object:
        nonlocal calls
        calls += 1
        if calls == 1:
            started.set()
            await finish.wait()
            raise failure
        return None

    async def observe() -> object:
        observer_entered.set()
        return await scope.get_instance_async(key, registration, create_instance)

    with ScopeManager.enter_scope(), ScopeManager.enter_session():
        async with _pending_scope_tasks() as tasks:
            creator = asyncio.create_task(
                scope.get_instance_async(key, registration, create_instance)
            )
            tasks.append(creator)
            try:
                async with asyncio.timeout(5):
                    await started.wait()
                    observer = asyncio.create_task(observe())
                    tasks.append(observer)
                    await observer_entered.wait()
                    if outcome == "cancellation":
                        creator.cancel()
                    else:
                        finish.set()
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    if outcome == "cancellation":
                        assert all(isinstance(result, asyncio.CancelledError) for result in results)
                    else:
                        assert all(result is failure for result in results)
                    assert calls == 1
                    assert (
                        await scope.get_instance_async(key, registration, create_instance) is None
                    )
                    assert (
                        await scope.get_instance_async(key, registration, create_instance) is None
                    )
                    assert calls == 2
            finally:
                finish.set()


@pytest.mark.asyncio
async def test_singleton_publication_cancellation_notifies_waiters_and_recovers() -> None:
    lock = asyncio.Lock()
    scope = ScopeManager(0, lock=lock)
    key = NameKey("publication-recovery")
    registration = Registration(factory=object, scope=Scope.SINGLETON, version=0)
    started, finish, returning, observing = (asyncio.Event() for _ in range(4))
    calls = 0

    async def create_instance() -> object:
        nonlocal calls
        calls += 1
        if calls == 1:
            started.set()
            await finish.wait()
            returning.set()
        return None

    async def observe() -> object:
        observing.set()
        return await scope.get_instance_async(key, registration, create_instance)

    async with _pending_scope_tasks() as tasks:
        creator = asyncio.create_task(scope.get_instance_async(key, registration, create_instance))
        tasks.append(creator)
        try:
            async with asyncio.timeout(5):
                await started.wait()
                observer = asyncio.create_task(observe())
                tasks.append(observer)
                await observing.wait()
                await lock.acquire()
                finish.set()
                await returning.wait()
                creator.cancel()
                lock.release()
                results = await asyncio.gather(*tasks, return_exceptions=True)
                assert all(isinstance(result, asyncio.CancelledError) for result in results)
                assert list(scope.iter_singletons()) == []
                assert await scope.get_instance_async(key, registration, create_instance) is None
                assert await scope.get_instance_async(key, registration, create_instance) is None
                assert calls == 2
        finally:
            finish.set()
            if lock.locked():
                lock.release()
