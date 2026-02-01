"""Pytest fixtures for di-effect."""

from typing import List

import pytest

from di_effect_core.events import EventEnvelope
from di_effect_core.graph import DependencyGraph
from di_effect_core.hooks import HookManager
from di_effect_core.hooks import hookimpl
from di_effect_core.injector import Injector
from di_effect_core.registry import Registry


class HookRecorder:
    """Collects hook events for assertions."""

    def __init__(self) -> None:
        self.events: List[EventEnvelope] = []

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        self.events.append(event)


@pytest.fixture
def hooks() -> HookManager:
    return HookManager()


@pytest.fixture
def registry() -> Registry:
    return Registry()


@pytest.fixture
def graph() -> DependencyGraph:
    return DependencyGraph()


@pytest.fixture
def injector(hooks: HookManager, registry: Registry, graph: DependencyGraph) -> Injector:
    return Injector(registry=registry, graph=graph, hooks=hooks)


@pytest.fixture
def hook_recorder(hooks: HookManager) -> HookRecorder:
    recorder = HookRecorder()
    hooks.register(recorder)
    return recorder


__all__ = [
    'HookRecorder',
    'hooks',
    'registry',
    'graph',
    'injector',
    'hook_recorder',
]
