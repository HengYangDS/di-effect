"""Pytest fixtures for di-effect.

Responsibility: Define fixtures for injectors and test utilities.
Usage: Use in tests to build DI contexts.
Boundary: Not for production usage.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.events.envelope import EventEnvelope as _EventEnvelope
    from di_effect_core.graph.core import DependencyGraph as _DependencyGraph
    from di_effect_core.hooks.core import HookManager as _HookManager
    from di_effect_core.injector.variants.core import Injector as _Injector
    from di_effect_core.registry.core import Registry as _Registry
else:
    _EventEnvelope = Any
    _DependencyGraph = Any
    _HookManager = Any
    _Injector = Any
    _Registry = Any

# ============================================================================
# Types and Constants
# ============================================================================

_pluggy = cast('Any', importlib.import_module('pluggy'))

# ============================================================================
# Definition Bindings
# ============================================================================

_pytest = cast('Any', importlib.import_module('pytest'))
_hookimpl = _pluggy.HookimplMarker('di_effect_core')

# ============================================================================
# Public API
# ============================================================================


class HookRecorder:
    """Collects hook events for assertions."""

    def __init__(self) -> None:
        """Initialize an empty hook event buffer."""
        self.events: list[_EventEnvelope] = []

    @_hookimpl
    def on_event(self, event: _EventEnvelope) -> None:
        """Record a dispatched event."""
        self.events.append(event)


@_pytest.fixture
def hooks() -> '_HookManager':
    """Provide a hook manager for tests."""
    from di_effect_core.hooks.core import HookManager

    return HookManager()


@_pytest.fixture
def registry() -> '_Registry':
    """Provide a registry for tests."""
    from di_effect_core.registry.core import Registry

    return Registry()


@_pytest.fixture
def graph() -> '_DependencyGraph':
    """Provide a dependency graph for tests."""
    from di_effect_core.graph.core import DependencyGraph

    return DependencyGraph()


@_pytest.fixture
def injector(
    hooks: '_HookManager',
    registry: '_Registry',
    graph: '_DependencyGraph',
) -> '_Injector':
    """Provide an injector wired with registry, graph, and hooks."""
    from di_effect_core.injector.variants.core import Injector

    return Injector(registry=registry, graph=graph, hooks=hooks)


@_pytest.fixture
def hook_recorder(hooks: _HookManager) -> HookRecorder:
    """Register and return a hook event recorder."""
    recorder = HookRecorder()
    hooks.register(recorder)
    return recorder
