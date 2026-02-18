"""Plan cache key helpers.

Responsibility: Derive stable cache keys for computations.
Usage: Use when caching compiled plans.
Boundary: No plan execution or compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from di_effect_core.computation.core import Computation
from di_effect_core.injector.resolution import _comp_key

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'comp_cache_key',
]

# ============================================================================
# Public API
# ============================================================================


def comp_cache_key(injector: 'Injector', computation: Computation) -> object:
    return _comp_key(
        computation,
        registry_token=id(injector._registry),
        graph_token=id(injector._graph),
        registry_version=injector._version,
        graph_version=injector._graph_version,
    )
