"""Tests that a scope tears down what its providers declared, every teardown, in reverse order."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import functools
import time
from collections.abc import AsyncIterator
from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Iterator
from contextlib import ExitStack
from contextlib import contextmanager

import pytest

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.runtime.teardown import DeclaredTeardown
from di_effect_core.scope.runtime.teardown import ScopeTeardown

# ============================================================================
# Private Helpers
# ============================================================================

_LOG: list[str] = []


class Resource:
    def __init__(self, name: str) -> None:
        self.name = name


class First(Resource):
    pass


class Second(Resource):
    pass


class _Interrupt(BaseException):
    """Stands for a KeyboardInterrupt or SystemExit that arrives inside a teardown."""


class Closable:
    """Has close() but no declared teardown."""

    def close(self) -> None:
        _LOG.append("Closable.close")


def _first() -> Iterator[First]:
    _LOG.append("enter first")
    yield First("first")
    _LOG.append("exit first")


def _second(first: Inject[First]) -> Iterator[Second]:
    _LOG.append("enter second")
    yield Second(first.name)
    _LOG.append("exit second")


@contextmanager
def _decorated() -> Generator[Second]:
    _LOG.append("enter decorated")
    yield Second("decorated")
    _LOG.append("exit decorated")


def _failing_first() -> Iterator[First]:
    yield First("first")
    raise OSError("disk")


@contextmanager
def _lifetime(injector: Injector, scope: Scope) -> Generator[None]:
    """Open the lifetime that holds instances of ``scope`` and end it on exit."""
    if scope is Scope.SINGLETON:
        yield
        injector.shutdown()
        return
    with injector.scope() if scope is Scope.REQUEST else injector.session_scope():
        yield


@contextmanager
def _recorded(name: str, failure: BaseException | None = None) -> Generator[str]:
    yield name
    _LOG.append(f"exit {name}")
    if failure is not None:
        raise failure


def _enter_singleton(scope: ScopeManager, name: str, failure: BaseException) -> None:
    """Enter a singleton in this scope whose teardown raises ``failure`` when it runs."""

    def create() -> DeclaredTeardown:
        return DeclaredTeardown(_recorded(name, failure))

    registration = Registration(factory=create, scope=Scope.SINGLETON, version=0)
    scope.get_instance(NameKey(name), registration, create)


def _context_chain(exception: BaseException) -> list[BaseException]:
    """Read an exception's context chain, stopping if it loops."""
    chain: list[BaseException] = []
    node: BaseException | None = exception
    while node is not None and len(chain) < 16:
        chain.append(node)
        node = node.__context__
    return chain


class Initialized:
    def __init__(self) -> None:
        self.initialized = False

    def __post_init__(self) -> None:
        self.initialized = True


def _initialized() -> Iterator[Initialized]:
    yield Initialized()


def _logged[**P, T](fn: Callable[P, T]) -> Callable[P, T]:
    """A plain decorator that keeps the wrapped function's name and signature."""

    @functools.wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        return fn(*args, **kwargs)

    return wrapper


@pytest.fixture(autouse=True)
def _clear_log() -> None:
    _LOG.clear()


# ============================================================================
# Tests: ScopeTeardown
# ============================================================================


def test_teardowns_run_in_reverse_order_of_entry() -> None:
    teardown = ScopeTeardown()

    values = [teardown.enter(DeclaredTeardown(_recorded(name))) for name in ("a", "b", "c")]
    teardown.close()

    assert values == ["a", "b", "c"]
    assert _LOG == ["exit c", "exit b", "exit a"]


def test_every_teardown_runs_and_one_failure_is_raised_itself() -> None:
    teardown = ScopeTeardown()
    teardown.enter(DeclaredTeardown(_recorded("a")))
    teardown.enter(DeclaredTeardown(_recorded("b", OSError("disk"))))

    with pytest.raises(OSError, match="disk"):
        teardown.close()

    assert _LOG == ["exit b", "exit a"]


def test_several_failures_are_raised_as_one_exception_group() -> None:
    teardown = ScopeTeardown()
    teardown.enter(DeclaredTeardown(_recorded("a", ValueError("one"))))
    teardown.enter(DeclaredTeardown(_recorded("b", OSError("two"))))

    with pytest.raises(ExceptionGroup) as caught:
        teardown.close()

    assert [type(error) for error in caught.value.exceptions] == [OSError, ValueError]
    assert _LOG == ["exit b", "exit a"]


def test_an_interrupting_teardown_keeps_the_failures_of_the_others() -> None:
    teardown = ScopeTeardown()
    teardown.enter(DeclaredTeardown(_recorded("a", OSError("a"))))
    teardown.enter(DeclaredTeardown(_recorded("b", _Interrupt())))
    teardown.enter(DeclaredTeardown(_recorded("c", ValueError("c"))))

    with pytest.raises(_Interrupt) as caught:
        teardown.close()

    context = caught.value.__context__
    assert isinstance(context, ExceptionGroup)
    assert [type(error) for error in context.exceptions] == [ValueError, OSError]
    assert _LOG == ["exit c", "exit b", "exit a"]
    teardown.close()


def test_the_failures_join_the_end_of_an_interrupt_chain() -> None:
    teardown = ScopeTeardown()
    teardown.enter(DeclaredTeardown(_recorded("a", OSError("a"))))
    teardown.enter(DeclaredTeardown(_recorded("b", _Interrupt("b"))))
    teardown.enter(DeclaredTeardown(_recorded("c", _Interrupt("c"))))

    with pytest.raises(_Interrupt, match="b") as caught:
        teardown.close()

    earlier = caught.value.__context__
    assert isinstance(earlier, _Interrupt)
    assert str(earlier) == "c"
    assert isinstance(earlier.__context__, OSError)


def test_cleanup_leaves_the_pending_exception_untouched() -> None:
    first, second = _Interrupt("first"), _Interrupt("second")
    teardown = ScopeTeardown()
    teardown.enter(DeclaredTeardown(_recorded("a", OSError("a"))))
    teardown.enter(DeclaredTeardown(_recorded("b", ValueError("b"))))
    teardown.enter(DeclaredTeardown(_recorded("c", second)))
    teardown.enter(DeclaredTeardown(_recorded("d", first)))
    pending = RuntimeError("pending")

    with pytest.raises(_Interrupt) as caught:
        try:
            raise pending
        finally:
            teardown.close()

    chain = _context_chain(caught.value)
    assert chain[:2] == [second, first]
    assert isinstance(chain[2], ExceptionGroup)
    assert chain[3:] == [pending]
    assert pending.__context__ is None


def test_each_exception_keeps_the_context_it_was_raised_with() -> None:
    @contextmanager
    def nested(name: str, failure: BaseException, cause: BaseException) -> Generator[str]:
        yield name
        try:
            raise cause
        finally:
            raise failure

    teardown = ScopeTeardown()
    teardown.enter(DeclaredTeardown(nested("a", _Interrupt("b"), ValueError("cause b"))))
    teardown.enter(DeclaredTeardown(nested("c", _Interrupt("d"), ValueError("cause d"))))
    pending = RuntimeError("pending")

    with pytest.raises(_Interrupt, match="b") as caught:
        try:
            raise pending
        finally:
            teardown.close()

    assert [str(error) for error in _context_chain(caught.value)] == [
        "b",
        "cause b",
        "d",
        "cause d",
        "pending",
    ]


def test_an_exception_raised_by_two_teardowns_joins_the_chain_once() -> None:
    shared, other, last = _Interrupt("shared"), _Interrupt("other"), _Interrupt("last")
    teardown = ScopeTeardown()
    for name, raised in (("a", last), ("b", shared), ("c", other), ("d", shared)):
        teardown.enter(DeclaredTeardown(_recorded(name, raised)))

    with pytest.raises(_Interrupt, match="last") as caught:
        teardown.close()

    assert _context_chain(caught.value) == [last, shared, other]


def test_a_teardown_that_raises_the_pending_exception_adds_nothing() -> None:
    pending = RuntimeError("pending")
    interrupt = _Interrupt("interrupt")
    teardown = ScopeTeardown()
    teardown.enter(DeclaredTeardown(_recorded("a", pending)))
    teardown.enter(DeclaredTeardown(_recorded("b", interrupt)))

    with pytest.raises(_Interrupt) as caught:
        try:
            raise pending
        finally:
            teardown.close()

    assert _context_chain(caught.value) == [interrupt, pending]
    assert pending.__context__ is None


def test_an_exception_delivered_while_the_stack_runs_joins_the_record() -> None:
    failure = OSError("recorded")
    escaped = _Interrupt("escaped")

    class EscapingStack(ExitStack):
        """Stands for an interrupt delivered between two exits, outside any teardown."""

        def __init__(self) -> None:
            super().__init__()
            self.calls = 0

        def close(self) -> None:
            self.calls += 1
            if self.calls == 1:
                raise escaped

    stack = EscapingStack()
    teardown = ScopeTeardown()
    teardown._raised.append(failure)
    teardown._stack = stack

    with pytest.raises(_Interrupt, match="escaped") as caught:
        teardown.close()

    assert _context_chain(caught.value) == [escaped, failure]
    teardown.close()
    assert stack.calls == 2


def test_a_transition_keeps_the_failure_of_each_scope_it_retires() -> None:
    scope = ScopeManager(0)
    _enter_singleton(scope, "older", _Interrupt("older"))

    with pytest.raises(_Interrupt, match="older") as caught, scope.version_transition():
        scope.update_version(1)
        _enter_singleton(scope, "newer", OSError("newer"))
        scope.update_version(2)

    assert [type(exc) for exc in _context_chain(caught.value)] == [_Interrupt, OSError]
    assert _LOG == ["exit newer", "exit older"]


def test_a_transition_keeps_the_failures_of_the_scopes_beside_the_caller_exception() -> None:
    scope = ScopeManager(0)
    _enter_singleton(scope, "older", OSError("older"))
    caller = RuntimeError("caller")

    with pytest.raises(ExceptionGroup) as caught, scope.version_transition():
        scope.update_version(1)
        _enter_singleton(scope, "newer", ValueError("newer"))
        scope.update_version(2)
        raise caller

    assert [type(error) for error in caught.value.exceptions] == [ValueError, OSError]
    assert caught.value.__context__ is caller
    assert caller.__context__ is None


def test_a_transition_ends_its_interrupt_chain_at_the_callers_exception() -> None:
    scope = ScopeManager(0)
    _enter_singleton(scope, "older", _Interrupt("older"))
    caller = RuntimeError("caller")

    with pytest.raises(_Interrupt, match="older") as caught, scope.version_transition():
        scope.update_version(1)
        _enter_singleton(scope, "newer", OSError("newer"))
        scope.update_version(2)
        raise caller

    kinds = [type(exc) for exc in _context_chain(caught.value)]
    assert kinds == [_Interrupt, OSError, RuntimeError]
    assert caught.value.__context__ is not caller
    assert caller.__context__ is None


def test_a_transition_raises_an_interrupt_of_the_newest_scope_it_retires() -> None:
    scope = ScopeManager(0)
    _enter_singleton(scope, "older", OSError("older"))

    with pytest.raises(_Interrupt, match="newer") as caught, scope.version_transition():
        scope.update_version(1)
        _enter_singleton(scope, "newer", _Interrupt("newer"))
        scope.update_version(2)

    assert [type(exc) for exc in _context_chain(caught.value)] == [_Interrupt, OSError]
    assert _LOG == ["exit newer", "exit older"]


def test_a_transition_drops_a_retired_teardowns_raise_of_the_callers_exception() -> None:
    scope = ScopeManager(0)
    caller = RuntimeError("caller")
    _enter_singleton(scope, "older", caller)
    _enter_singleton(scope, "newer", OSError("newer"))

    with pytest.raises(OSError, match="newer") as caught, scope.version_transition():
        scope.update_version(1)
        scope.update_version(2)
        raise caller

    assert caught.value.__context__ is caller
    assert caller.__context__ is None


def test_a_transition_that_retires_nothing_raises_nothing() -> None:
    scope = ScopeManager(0)

    with scope.version_transition():
        scope.update_version(1)

    with scope.version_transition():
        pass

    assert _LOG == []


def test_a_teardown_whose_enter_fails_is_never_exited() -> None:
    @contextmanager
    def refuses() -> Generator[str]:
        raise RuntimeError("no lock")
        yield "never"  # pragma: no cover

    teardown = ScopeTeardown()
    with pytest.raises(RuntimeError, match="no lock"):
        teardown.enter(DeclaredTeardown(refuses()))
    teardown.close()

    assert _LOG == []


# ============================================================================
# Tests: providers that declare a teardown
# ============================================================================


def test_request_scope_tears_down_its_providers_in_reverse_order_of_creation() -> None:
    injector = Injector()
    injector.register(First, _first, scope=Scope.REQUEST)
    injector.register(Second, _second, scope=Scope.REQUEST)

    with injector.scope():
        second = injector.resolve(Second)
        assert isinstance(second, Second)
        assert _LOG == ["enter first", "enter second"]

    assert _LOG == ["enter first", "enter second", "exit second", "exit first"]


def test_session_scope_tears_down_its_providers_at_its_end() -> None:
    injector = Injector()
    injector.register(Second, _decorated, scope=Scope.SESSION)

    with injector.session_scope():
        injector.resolve(Second)

    assert _LOG == ["enter decorated", "exit decorated"]


def test_singletons_are_torn_down_at_shutdown() -> None:
    injector = Injector()
    injector.register(First, _first, scope=Scope.SINGLETON)
    injector.resolve(First)

    injector.shutdown()

    assert _LOG == ["enter first", "exit first"]


def test_a_failing_teardown_does_not_stop_the_others() -> None:
    injector = Injector()
    injector.register(First, _failing_first, scope=Scope.REQUEST)
    injector.register(Second, _decorated, scope=Scope.REQUEST)

    with pytest.raises(OSError, match="disk"), injector.scope():
        injector.resolve(Second)
        injector.resolve(First)

    assert _LOG == ["enter decorated", "exit decorated"]


def test_several_failing_teardowns_are_raised_as_one_group() -> None:
    def failing_second() -> Iterator[Second]:
        yield Second("second")
        raise ValueError("lock")

    injector = Injector()
    injector.register(First, _failing_first, scope=Scope.REQUEST)
    injector.register(Second, failing_second, scope=Scope.REQUEST)

    with pytest.raises(ExceptionGroup) as caught, injector.scope():
        injector.resolve(First)
        injector.resolve(Second)

    assert [type(error) for error in caught.value.exceptions] == [ValueError, OSError]


@pytest.mark.parametrize("scope", [Scope.REQUEST, Scope.SESSION, Scope.SINGLETON])
def test_an_instance_reached_through_an_alias_is_disposed_once(scope: Scope) -> None:
    injector = Injector()
    injector.register(First, _first, scope=scope)
    injector.alias(NameKey("first.alias"), TypeKey(First))
    injector.register(Second, _decorated, scope=scope)

    with _lifetime(injector, scope):
        first = injector.resolve(First)
        assert injector.resolve(NameKey("first.alias")) is first
        injector.resolve(Second)

    assert _LOG == ["enter first", "enter decorated", "exit decorated", "exit first"]


def test_a_scope_closes_neither_a_bound_value_nor_an_undeclared_instance() -> None:
    injector = Injector()
    injector.register(Closable, scope=Scope.REQUEST)

    with injector.scope(bound=Closable()):
        injector.resolve(Closable)

    assert _LOG == []


def test_a_teardown_provider_is_refused_for_the_transient_scope() -> None:
    injector = Injector(config=DIConfig(use_global_cache=True))

    with pytest.raises(ValueError, match="transient"):
        injector.register(First, _first, scope=Scope.TRANSIENT)
    with pytest.raises(ValueError, match="transient"):
        injector.register_cached(First, _first)


def test_an_asynchronous_generator_provider_is_refused() -> None:
    async def provider() -> AsyncIterator[First]:
        yield First("first")

    with pytest.raises(TypeError, match="asynchronous generator"):
        AsyncInjector().register(First, provider, scope=Scope.REQUEST)


def test_async_injector_tears_down_a_request_scope() -> None:
    injector = AsyncInjector()
    injector.register(First, _first, scope=Scope.REQUEST)
    injector.register(Second, _second, scope=Scope.REQUEST)

    async def main() -> None:
        async with injector.scope():
            await injector.resolve(Second)

    asyncio.run(main())

    assert _LOG == ["enter first", "enter second", "exit second", "exit first"]


def test_an_enter_after_the_scope_ended_exits_at_once_and_raises() -> None:
    teardown = ScopeTeardown()
    teardown.close()

    with pytest.raises(ContractError, match="ended"):
        teardown.enter(DeclaredTeardown(_recorded("late")))

    assert _LOG == ["exit late"]


def test_a_teardown_entered_after_its_scope_ended_still_runs() -> None:
    class Failing:
        pass

    def slow() -> Iterator[First]:
        time.sleep(0.2)
        _LOG.append("open")
        yield First("first")
        _LOG.append("close")

    async def fail() -> Failing:
        await asyncio.sleep(0.02)
        raise ValueError("boom")

    def compute(first: Inject[First], failing: Inject[Failing]) -> Result[Exception, int]:
        return Result.success(1)

    injector = AsyncInjector()
    injector.register(First, slow, scope=Scope.REQUEST)
    injector.register(Failing, fail, scope=Scope.TRANSIENT)

    async def main() -> None:
        async with injector.scope():
            with pytest.raises(ValueError, match="boom"):
                await injector.run(compute)

    asyncio.run(main())

    assert _LOG == ["open", "close"]


def test_singletons_are_torn_down_when_the_registry_changes() -> None:
    injector = Injector()
    injector.register(First, _first, scope=Scope.SINGLETON)
    injector.resolve(First)

    injector.register(Second, lambda: Second("second"), scope=Scope.SINGLETON)

    assert _LOG == ["enter first", "exit first"]


def test_a_failing_singleton_teardown_raises_after_the_registration_completes() -> None:
    injector = Injector()
    injector.register(First, _failing_first, scope=Scope.SINGLETON)
    injector.resolve(First)

    with pytest.raises(OSError, match="disk"):
        injector.register(Second, lambda: Second("second"), scope=Scope.SINGLETON)

    resolved = injector.resolve(Second)
    assert isinstance(resolved, Second)
    assert resolved.name == "second"


@pytest.mark.parametrize("make", [Injector, AsyncInjector], ids=["Injector", "AsyncInjector"])
def test_post_init_runs_on_the_value_a_teardown_provider_yields(
    make: type[Injector | AsyncInjector],
) -> None:
    injector = make()
    injector.register(Initialized, _initialized, scope=Scope.SINGLETON)

    outcome = injector.resolve(Initialized)
    value = asyncio.run(outcome) if asyncio.iscoroutine(outcome) else outcome

    assert isinstance(value, Initialized)
    assert value.initialized


def test_a_generator_provider_behind_a_plain_decorator_declares_its_teardown() -> None:
    injector = Injector()
    injector.register(First, _logged(_first), scope=Scope.REQUEST)

    with injector.scope():
        assert isinstance(injector.resolve(First), First)

    assert _LOG == ["enter first", "exit first"]


def test_async_injector_tears_down_a_session_and_its_singletons() -> None:
    injector = AsyncInjector()
    injector.register(First, _first, scope=Scope.SINGLETON)
    injector.register(Second, _decorated, scope=Scope.SESSION)

    async def main() -> None:
        async with injector.session_scope():
            await injector.resolve(Second)
        await injector.resolve(First)

    asyncio.run(main())
    assert _LOG == ["enter decorated", "exit decorated", "enter first"]

    injector.shutdown()
    assert _LOG == ["enter decorated", "exit decorated", "enter first", "exit first"]


def test_async_post_init_of_a_yielded_value_runs_on_the_event_loop() -> None:
    class OnLoop:
        def __post_init__(self) -> None:
            asyncio.get_running_loop()
            _LOG.append("post_init on the loop")

    def provider() -> Iterator[OnLoop]:
        yield OnLoop()

    injector = AsyncInjector()
    injector.register(OnLoop, provider, scope=Scope.SINGLETON)

    assert isinstance(asyncio.run(injector.resolve(OnLoop)), OnLoop)
    assert _LOG == ["post_init on the loop"]


def test_a_failing_post_init_leaves_the_teardown_to_its_scope() -> None:
    class Refuses:
        def __post_init__(self) -> None:
            raise ValueError("not ready")

    def provider() -> Iterator[Refuses]:
        _LOG.append("open")
        yield Refuses()
        _LOG.append("release")

    injector = Injector()
    injector.register(Refuses, provider, scope=Scope.REQUEST)

    with injector.scope():
        with pytest.raises(ContractError, match="post_init failed"):
            injector.resolve(Refuses)
        assert _LOG == ["open"]

    assert _LOG == ["open", "release"]
