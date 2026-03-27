"""Plan cache facade for injector composition.

Responsibility: Provide plan cache operations bound to an injector context.
Usage: Owned by Injector to expose cache helpers without mixins.
Boundary: No plan compilation or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

from di_effect_core.injector.plan_cache.core import PlanCacheStats
from di_effect_core.injector.plan_cache.ops import _plan_cache_prune
from di_effect_core.injector.plan_cache.ops import diagnostics
from di_effect_core.injector.plan_cache.ops import plan_cache_clear
from di_effect_core.injector.plan_cache.ops import plan_cache_entries
from di_effect_core.injector.plan_cache.ops import plan_cache_prune
from di_effect_core.injector.plan_cache.ops import plan_cache_snapshot
from di_effect_core.injector.plan_cache.ops import plan_cache_stats
from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PlanCacheFacade',
]

# ============================================================================
# Public API
# ============================================================================


class PlanCacheFacade:
    """Expose plan cache operations bound to a context."""

    def __init__(self, ctx: InjectorContext) -> None:
        """Initialize with an injector context.

        Args:
            ctx (InjectorContext): Injector context used for cache operations.
        """
        self._ctx = ctx

    def stats(self) -> PlanCacheStats:
        """Return plan cache statistics.

        Returns:
            PlanCacheStats: Computed result.
        """
        return plan_cache_stats(self._ctx)

    def clear(self) -> None:
        """Clear the plan cache."""
        return plan_cache_clear(self._ctx)

    def prune(self, *, strict: Optional[bool] = None) -> dict:
        """Prune the plan cache based on policy.

        Args:
            strict (Optional[bool]): Optional override for strict pruning behavior.

        Returns:
            dict: Dictionary describing removed and remaining entries.
        """
        return plan_cache_prune(self._ctx, strict=strict)

    def entries(self) -> List[dict]:
        """Return a list of plan cache entries.

        Returns:
            List[dict]: Computed result.
        """
        return plan_cache_entries(self._ctx)

    def snapshot(self) -> dict:
        """Return a snapshot of the plan cache state.

        Returns:
            dict: Computed result.
        """
        return plan_cache_snapshot(self._ctx)

    def diagnostics(self) -> dict:
        """Return a diagnostic snapshot for debugging.

        Returns:
            dict: Computed result.
        """
        return diagnostics(self._ctx)

    def prune_internal(self, *, strict: Optional[bool], reason: str) -> dict:
        """Prune the plan cache with an explicit reason.

        Args:
            strict (Optional[bool]): Input strict.
            reason (str): Input reason.

        Returns:
            dict: Computed result.
        """
        return _plan_cache_prune(self._ctx, strict=strict, reason=reason)
