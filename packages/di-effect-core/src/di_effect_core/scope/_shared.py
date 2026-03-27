"""Shared scope helpers.

Responsibility: Provide internal helpers shared across scope modules so call sites stay consistent.
Usage: Internal-only; not part of public API.
Boundary: No scope mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Any
from typing import Mapping

from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _build_scope_stats(
    scope_context: ScopeContext,
    *,
    start_time: float,
    bindings: Mapping[str, Any],
) -> dict:
    """Build scope statistics for a completed scope operation.

    Args:
        scope_context (ScopeContext): Scope context that owns the active instances.
        start_time (float): Perf-counter timestamp captured before the operation.
        bindings (Mapping[str, Any]): Bound values visible within the scope.

    Returns:
        dict: Scope statistics payload with duration and instance counts.
    """
    return {
        'duration_ms': (time.perf_counter() - start_time) * 1000,
        'bindings_count': len(bindings),
        'instances_created': len(scope_context._instances),  # pylint: disable=protected-access
    }
