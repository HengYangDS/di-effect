"""Injector internal protocols.

Responsibility: Define minimal contracts for injector internals so ops stay decoupled.
Usage: Use for typing in plan/resolve/cache helpers.
Boundary: Internal only; not a public API surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Awaitable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union

from typing_extensions import Protocol
from typing_extensions import runtime_checkable

from di_effect_compat.map_backend import MapBackend
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.global_cache import GlobalCache
from di_effect_core.injector.plan_cache.core import _PlanCache
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registry import Registry
from di_effect_core.scope.manager import ScopeManager

if TYPE_CHECKING:
    from di_effect_core.injector.services.executor import Executor

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncResolveOps',
    'AsyncInjectorContext',
    'InjectorContext',
    'InjectorLike',
]

# ============================================================================
# Protocols
# ============================================================================


class InjectorContext(Protocol):
    """Protocol for internal injector collaborators."""

    _registry: Registry
    _graph: DependencyGraph
    _hooks: HookManager
    _config: DIConfig
    _scope: ScopeManager
    _plan_cache: _PlanCache
    _plan_cache_policy: str
    _plan_cache_auto_prune: bool
    _call_counts: Dict[object, int]
    _version: int
    _graph_version: int
    _map_backend_info: dict
    _global_cache: Optional[GlobalCache]

    @property
    def registry(self) -> Registry:
        """Return the registry used by injector collaborators."""
        ...

    def resolve(self, dep_key: DepKey) -> Any:
        """Resolve a dependency key synchronously.

        Args:
            dep_key (DepKey): Dependency key to resolve.

        Returns:
            Any: Resolved dependency value.
        """
        ...


class AsyncResolveOps(Protocol):
    """Protocol for async resolution helpers."""

    async def resolve_all(
        self,
        dep: Union[Mapping[str, Any], MapBackend[str, Any]],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a mapping of dependencies asynchronously.

        Args:
            dep (Union[Mapping[str, Any], MapBackend[str, Any]]): Dependency mapping or backend to resolve.
            overrides (Optional[Mapping[str, Any]]): Optional overrides applied during resolution.

        Returns:
            Dict[str, Any]: Dictionary of resolved dependency values.
        """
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
    def _hooks(self) -> HookManager: ...

    @_hooks.setter
    def _hooks(self, value: HookManager) -> None: ...

    @property
    def _config(self) -> DIConfig: ...

    @property
    def _scope(self) -> ScopeManager: ...

    @property
    def _executor(self) -> 'Executor': ...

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

    def resolve(self, dep_key: DepKey) -> Awaitable[Any]:
        """Resolve a dependency key asynchronously.

        Args:
            dep_key (DepKey): Dependency key to resolve.

        Returns:
            Awaitable[Any]: Awaitable resolving to the dependency value.
        """
        ...

    def _resolve_dependency(self, dep_type: Any) -> Awaitable[Any]:
        """Resolve a dependency descriptor asynchronously.

        Args:
            dep_type (Any): Dependency descriptor to resolve.

        Returns:
            Awaitable[Any]: Awaitable resolving to the dependency value.
        """
        ...


@runtime_checkable
class InjectorLike(Protocol):
    """Runtime-checkable protocol for injector wrappers."""

    def diagnostics(self) -> dict:
        """Return diagnostics about the injector state.

        Returns:
            dict: Diagnostics about the injector state.
        """
        ...

    @property
    def dependency_graph(self) -> DependencyGraph:
        """Return the current dependency graph."""
        ...

    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy.

        Args:
            strict (Optional[bool]): Optional override for strict pruning behavior.

        Returns:
            dict: Dictionary describing removed and remaining entries.
        """
        ...

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of plan cache entries.

        Returns:
            dict: Snapshot of plan cache entries.
        """
        ...
