"""Pytest fixtures for di-effect.

Responsibility: Define fixtures for injectors and test utilities.
Usage: Use in tests to build DI contexts.
Boundary: Not for production usage.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import List

import pluggy
import pytest

if TYPE_CHECKING:
    from di_effect_core.events.envelope import EventEnvelope
    from di_effect_core.graph.core import DependencyGraph
    from di_effect_core.hooks.core import HookManager
    from di_effect_core.injector.core import Injector
    from di_effect_core.registry.registry import Registry
else:
    EventEnvelope = Any
    DependencyGraph = Any
    HookManager = Any
    Injector = Any
    Registry = Any

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'HookRecorder',
    'hooks',
    'registry',
    'graph',
    'injector',
    'hook_recorder',
]

# ============================================================================
# Types and Constants
# ============================================================================

hookimpl = pluggy.HookimplMarker('di_effect_core')

# ============================================================================
# Public API
# ============================================================================


class HookRecorder:
    """Collects hook events for assertions."""

    def __init__(self) -> None:
        self.events: List['EventEnvelope'] = []

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        self.events.append(event)


@pytest.fixture
def hooks() -> 'HookManager':
    from di_effect_core.hooks.core import HookManager

    return HookManager()


@pytest.fixture
def registry() -> 'Registry':
    from di_effect_core.registry.registry import Registry

    return Registry()


@pytest.fixture
def graph() -> 'DependencyGraph':
    from di_effect_core.graph.core import DependencyGraph

    return DependencyGraph()


@pytest.fixture
def injector(hooks: 'HookManager', registry: 'Registry', graph: 'DependencyGraph') -> 'Injector':
    from di_effect_core.injector.core import Injector

    return Injector(registry=registry, graph=graph, hooks=hooks)


@pytest.fixture
def hook_recorder(hooks: HookManager) -> HookRecorder:
    recorder = HookRecorder()
    hooks.register(recorder)
    return recorder
