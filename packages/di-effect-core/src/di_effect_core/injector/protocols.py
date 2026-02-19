"""Injector internal protocols.

Responsibility: Define minimal contracts for injector internals so ops stay decoupled.
Usage: Use for typing in plan/resolve/cache helpers.
Boundary: Internal only; not a public API surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from typing_extensions import Protocol

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.global_cache import GlobalCache
from di_effect_core.injector.plan_cache.core import _PlanCache
from di_effect_core.registry.registry import Registry
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'InjectorContext',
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
    _global_cache: Optional[GlobalCache]
