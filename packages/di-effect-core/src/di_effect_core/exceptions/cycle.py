"""Dependency cycle error.

Responsibility: Define errors for dependency cycles so failures stay explicit.
Usage: Raise when detecting a cycle in dependency graph.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_core.exceptions._shared import _build_context
from di_effect_core.exceptions.base import Error
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display

# ============================================================================
# Exports
# ============================================================================

__all__ = ['DependencyCycleError']

# ============================================================================
# Public API
# ============================================================================


class DependencyCycleError(Error):
    """Dependency cycle detected.

    Attributes:
        default_code: Default structured error code for dependency cycles.
    """

    default_code = 'DI-GRAPH-001'

    def __init__(
        self,
        cycle: Sequence[DepKey],
        *,
        entrypoint: Optional[DepKey] = None,
        registry_version: Optional[int] = None,
        scope: Optional[str] = None,
        path: Optional[Sequence[DepKey]] = None,
        lazy: bool = False,
    ) -> None:
        """Initialize a dependency cycle error.

        Args:
            cycle (Sequence[DepKey]): Sequence of dependency keys in the cycle.
            entrypoint (Optional[DepKey]): Optional entrypoint key for the cycle.
            registry_version (Optional[int]): Optional registry version indicator.
            scope (Optional[str]): Optional scope name.
            path (Optional[Sequence[DepKey]]): Optional path of dependency keys.
            lazy (bool): Whether the cycle is from lazy dependencies.
        """
        cycle_labels = [key_display(item) for item in cycle]
        cycle_str = ' -> '.join(cycle_labels)
        msg = f'Dependency cycle: {cycle_str}'
        if lazy:
            msg = f'Lazy dependency cycle: {cycle_str}'

        key = entrypoint or (cycle[0] if cycle else None)
        context = _build_context(
            dep_key=key,
            path=path or cycle,
            registry_version=registry_version,
            scope=scope,
            cycle=cycle,
            suggestions=[],
            lazy=lazy,
        )
        super().__init__(msg, **context)
