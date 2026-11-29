"""Injector internal protocols.

Responsibility: Define minimal contracts for injector internals so ops stay decoupled.
Usage: Use for typing in plan/resolve/cache helpers.
Boundary: Internal only; not a public API surface.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Protocol

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from collections.abc import Awaitable

    from di_effect_core.graph.core import DependencyGraph
    from di_effect_core.hooks.core import HookManager
    from di_effect_core.injector.config import DIConfig
    from di_effect_core.injector.global_cache import GlobalCache
    from di_effect_core.injector.plan_cache.core import PlanCache
    from di_effect_core.injector.services.sync.executor import Executor
    from di_effect_core.keys.core import DepKey
    from di_effect_core.registry.core import Registry
    from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Protocols
# ============================================================================


class InjectorContext(Protocol):
    """Protocol for internal injector collaborators."""

    _registry: Registry
    _graph: DependencyGraph
    _config: DIConfig
    _scope: ScopeManager
    _plan_cache: PlanCache
    _plan_cache_policy: str
    _plan_cache_auto_prune: bool
    _call_counts: dict[object, int]
    _version: int
    _graph_version: int
    _map_backend_info: dict
    _global_cache: GlobalCache | None

    @property
    def registry(self) -> Registry:
        """Return the registry used by injector collaborators."""
        ...

    @property
    def hooks(self) -> HookManager:
        """Return the hook manager the injector emits to."""
        ...

    def resolve(self, dep_key: DepKey) -> object:
        """Resolve a dependency key synchronously."""
        ...


class AsyncInjectorContext(Protocol):
    """Protocol for async injector collaborators."""

    @property
    def _registry(self) -> Registry: ...

    @property
    def _graph(self) -> DependencyGraph: ...

    @_graph.setter
    def _graph(self, value: DependencyGraph) -> None: ...

    @property
    def hooks(self) -> HookManager:
        """Return the hook manager the injector emits to."""
        ...

    @property
    def _config(self) -> DIConfig: ...

    @property
    def _scope(self) -> ScopeManager: ...

    @property
    def _executor(self) -> Executor: ...

    @property
    def _version(self) -> int: ...

    @_version.setter
    def _version(self, value: int) -> None: ...

    @property
    def _graph_version(self) -> int: ...

    @_graph_version.setter
    def _graph_version(self, value: int) -> None: ...

    @property
    def _map_backend_info(self) -> dict: ...

    def resolve(self, dep_key: DepKey) -> Awaitable[object]:
        """Resolve a dependency key asynchronously."""
        ...

    def _resolve_dependency(self, dep_type: object) -> Awaitable[object]:
        """Resolve a dependency descriptor asynchronously."""
        ...
