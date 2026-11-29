"""Tests that every path resolves dependencies in one order, by parameter name."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Private Helpers
# ============================================================================

_BUILT: list[str] = []


class Alpha:
    def __init__(self) -> None:
        _BUILT.append("alpha")


class Zulu:
    def __init__(self) -> None:
        _BUILT.append("zulu")


class Needs:
    """Declares its parameters against name order."""

    def __init__(self, zulu: Inject[Zulu], alpha: Inject[Alpha]) -> None:
        self.zulu = zulu
        self.alpha = alpha


def _registered[I: (Injector, AsyncInjector)](injector: I) -> I:
    _BUILT.clear()
    for cls in (Alpha, Zulu, Needs):
        injector.register(cls, scope=Scope.TRANSIENT)
    return injector


# ============================================================================
# Tests
# ============================================================================


def test_resolve_all_builds_in_name_order() -> None:
    injector = _registered(Injector())

    injector.resolve_all({"zulu": Zulu, "alpha": Alpha})

    assert _BUILT == ["alpha", "zulu"]


@pytest.mark.asyncio
async def test_async_resolve_all_starts_in_name_order() -> None:
    """Concurrent resolutions start, and their results are returned, in name order."""
    started: list[str] = []

    class Recorder:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            if event.name == "di.resolve.start":
                started.append(str(event.payload["dependency"]))

    hooks = HookManager()
    hooks.register(Recorder())
    injector = _registered(AsyncInjector())
    injector._hooks = hooks

    resolved = await injector.resolve_all({"zulu": Zulu, "alpha": Alpha})

    assert [name.rsplit(".", 1)[-1] for name in started] == ["Alpha", "Zulu"]
    assert list(resolved) == ["alpha", "zulu"]


def test_provider_factory_builds_its_parameters_in_name_order() -> None:
    injector = _registered(Injector())

    injector.resolve(Needs)

    assert _BUILT == ["alpha", "zulu"]


@pytest.mark.asyncio
async def test_async_provider_factory_builds_its_parameters_in_name_order() -> None:
    injector = _registered(AsyncInjector())

    await injector.resolve(Needs)

    assert _BUILT == ["alpha", "zulu"]
