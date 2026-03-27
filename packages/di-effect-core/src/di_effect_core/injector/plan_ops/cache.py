"""Plan cache key helpers.

Responsibility: Derive stable cache keys for computations so plan reuse is deterministic.
Usage: Use when caching compiled plans.
Boundary: No plan execution or compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from di_effect_core.computation.core import Computation
from di_effect_core.injector.resolution import _comp_key

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'comp_cache_key',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Public API
# ============================================================================


def comp_cache_key(injector: 'InjectorContext', computation: Computation) -> object:
    """Build a stable cache key for computation plan reuse.

    Args:
        injector (InjectorContext): Injector providing registry and graph metadata.
        computation (Computation): Computation to key for caching.

    Returns:
        object: Hashable cache key for plan cache lookup.

    Examples:
        >>> key = comp_cache_key(injector, computation)
    """
    return _comp_key(
        computation,
        registry_token=id(injector._registry),
        graph_token=id(injector._graph),
        registry_version=injector._version,
        graph_version=injector._graph_version,
    )
