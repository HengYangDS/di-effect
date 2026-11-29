"""Tests that every resolve that starts ends with an end or an error event, on both injectors."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.identity import key_id
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Private Helpers
# ============================================================================


class Recorder:
    """Records the name and the error type of each event."""

    def __init__(self) -> None:
        self.events: list[tuple[str, object]] = []

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        self.events.append((event.name, event.payload.get("error_type")))


def _observed[I: (Injector, AsyncInjector)](injector: I) -> tuple[I, Recorder]:
    recorder = Recorder()
    hooks = HookManager()
    hooks.register(recorder)
    injector._hooks = hooks
    return injector, recorder


class Left:
    pass


class Right:
    pass


def _left(right: Inject[Right]) -> Left:
    return Left()


def _right(left: Inject[Left]) -> Right:
    return Right()


class Unregistered:
    pass


class Broken:
    pass


def _broken() -> Broken:
    raise ZeroDivisionError("division by zero")


_CYCLE_EVENTS = [
    ("di.resolve.start", None),
    ("di.resolve.start", None),
    ("di.resolve.error", "DependencyCycleError"),
    ("di.resolve.error", "DependencyCycleError"),
]
_MISSING_EVENTS = [
    ("di.resolve.start", None),
    ("di.resolve.error", "DependencyNotFoundError"),
]
_BROKEN_EVENTS = [
    ("di.resolve.start", None),
    ("di.resolve.error", "ZeroDivisionError"),
]

# ============================================================================
# Tests
# ============================================================================


def test_cycle_emits_an_error_event_for_each_started_key() -> None:
    injector, recorder = _observed(Injector())
    injector.register(Left, _left)
    injector.register(Right, _right)

    with pytest.raises(DependencyCycleError):
        injector.resolve(Left)

    assert recorder.events == _CYCLE_EVENTS


def test_async_cycle_emits_an_error_event_for_each_started_key() -> None:
    injector, recorder = _observed(AsyncInjector())
    injector.register(Left, _left)
    injector.register(Right, _right)

    with pytest.raises(DependencyCycleError):
        asyncio.run(injector.resolve(Left))

    assert recorder.events == _CYCLE_EVENTS


def test_unregistered_key_emits_a_start_and_an_error_event() -> None:
    injector, recorder = _observed(Injector())

    with pytest.raises(DependencyNotFoundError):
        injector.resolve(Unregistered)

    assert recorder.events == _MISSING_EVENTS


def test_async_unregistered_key_emits_a_start_and_an_error_event() -> None:
    injector, recorder = _observed(AsyncInjector())

    with pytest.raises(DependencyNotFoundError):
        asyncio.run(injector.resolve(Unregistered))

    assert recorder.events == _MISSING_EVENTS


@pytest.mark.parametrize("make", [Injector, AsyncInjector], ids=["Injector", "AsyncInjector"])
def test_any_exception_of_a_factory_emits_an_error_event(
    make: type[Injector] | type[AsyncInjector],
) -> None:
    injector, recorder = _observed(make())
    injector.register(Broken, _broken, scope=Scope.TRANSIENT)

    with pytest.raises(ZeroDivisionError):
        outcome = injector.resolve(Broken)
        if asyncio.iscoroutine(outcome):
            asyncio.run(outcome)

    assert recorder.events == _BROKEN_EVENTS


def test_cycle_error_names_its_path_entry_point_and_key_type() -> None:
    injector = Injector()
    injector.register(Left, _left)
    injector.register(Right, _right)

    with pytest.raises(DependencyCycleError) as caught:
        injector.resolve(Left)

    left, right = key_id(TypeKey(Left)), key_id(TypeKey(Right))
    context = caught.value.context
    assert context["path"] == [left, right, left]
    assert context["cycle"] == [left, right, left]
    assert context["key"] == left
    assert context["key_type"] == "type"


def test_scope_events_are_not_built_without_listeners(monkeypatch: pytest.MonkeyPatch) -> None:
    import di_effect_core.injector.scopes as injector_scopes

    built: list[str] = []
    original = injector_scopes.scope_event

    def counting(name: str, *args: object, **kwargs: object) -> EventEnvelope:
        built.append(name)
        return original(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(injector_scopes, "scope_event", counting)

    with Injector().scope():
        pass

    assert built == []
