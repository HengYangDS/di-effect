"""Plan cache value models.

Responsibility: define reusable plan-cache statistics and entry payload models.
Usage: import from plan-cache runtime and operations that need stable cache value contracts.
Boundary: data contracts only; no cache state, policy normalization, or shared-instance logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.compiler.core import ExecutionPlan

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class PlanCacheStats:
    """Compiled plan cache metrics."""

    hits: int
    misses: int
    evictions: int
    size: int
    maxsize: int

    def to_dict(self) -> dict:
        """Serialize cache statistics to a dictionary."""
        return {
            'hits': self.hits,
            'misses': self.misses,
            'evictions': self.evictions,
            'size': self.size,
            'maxsize': self.maxsize,
        }


@attrs.define(slots=True)
class PlanCacheEntry:
    """One compiled-plan cache entry plus usage timestamps."""

    plan: ExecutionPlan
    compile_ms: float
    compiled_at: float
    last_used_at: Optional[float]
    uses: int = 0
