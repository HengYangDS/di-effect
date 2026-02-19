"""Injector plan cache operations mixin.

Responsibility: Provide plan cache inspection helpers for Injector.
Usage: Internal only; Injector composes these operations.
Boundary: No plan compilation or execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import List
from typing import Optional
from typing import cast

from di_effect_core.injector.plan_cache.core import PlanCacheStats
from di_effect_core.injector.plan_cache.ops import diagnostics
from di_effect_core.injector.plan_cache.ops import plan_cache_clear
from di_effect_core.injector.plan_cache.ops import plan_cache_entries
from di_effect_core.injector.plan_cache.ops import plan_cache_prune
from di_effect_core.injector.plan_cache.ops import plan_cache_snapshot
from di_effect_core.injector.plan_cache.ops import plan_cache_stats

# ============================================================================
# Exports
# ============================================================================

__all__ = []

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Private Helpers
# ============================================================================


class _PlanCacheOps:
    """Plan cache helper methods for Injector."""

    # Plan Cache
    def _as_injector(self) -> 'Injector':
        return cast('Injector', self)

    def plan_cache_stats(self) -> PlanCacheStats:
        """Return plan cache statistics."""
        return plan_cache_stats(self._as_injector())

    def plan_cache_clear(self) -> None:
        """Clear the plan cache."""
        return plan_cache_clear(self._as_injector())

    def plan_cache_prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy.

        Args:
            strict: Optional override for strict pruning behavior.
        Returns:
            Dictionary describing removed and remaining entries.
        """
        return plan_cache_prune(self._as_injector(), strict=strict)

    def plan_cache_entries(self) -> List[dict]:
        """Return a list of plan cache entries."""
        return plan_cache_entries(self._as_injector())

    def plan_cache_snapshot(self) -> dict:
        """Return a snapshot of the plan cache state."""
        return plan_cache_snapshot(self._as_injector())

    # Diagnostics
    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging."""
        return diagnostics(self._as_injector())
