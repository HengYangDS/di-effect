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

from di_effect_core.exceptions.foundation.base import Error
from di_effect_core.exceptions.foundation.context import build_error_context
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display

# ============================================================================
# Exceptions
# ============================================================================


class DependencyCycleError(Error):
    """Dependency cycle detected."""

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
        """Initialize a dependency cycle error."""
        cycle_labels = [key_display(item) for item in cycle]
        cycle_str = ' -> '.join(cycle_labels)
        msg = f'Dependency cycle: {cycle_str}'
        if lazy:
            msg = f'Lazy dependency cycle: {cycle_str}'

        key = entrypoint or (cycle[0] if cycle else None)
        context = build_error_context(
            dep_key=key,
            path=path or cycle,
            registry_version=registry_version,
            scope=scope,
            cycle=cycle,
            suggestions=[],
            lazy=lazy,
        )
        super().__init__(msg, **context)
