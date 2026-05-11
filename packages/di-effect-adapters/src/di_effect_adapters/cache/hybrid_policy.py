"""Hybrid cache activation policy helpers.

Responsibility: Define hybrid cache metrics and threshold policy decisions.
Usage: Import from cache selection code and focused tests.
Boundary: Policy evaluation only; Redis client and cache runtime live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class HybridCacheMetrics:
    """Runtime metrics used for deciding hybrid cache activation."""

    qps: float
    hit_rate: float
    miss_latency_ms: float
    cross_process_reuse: bool = False
    l2_latency_ms: Optional[float] = None


@frozen
class HybridCachePolicy:
    """Decision thresholds for enabling HybridCache."""

    min_qps: float = 200.0
    min_hit_rate: float = 0.60
    min_miss_latency_ms: float = 1.0
    require_cross_process_reuse: bool = False

    def should_enable(self, metrics: HybridCacheMetrics) -> bool:
        """Return whether metrics satisfy the policy."""
        return (
            metrics.qps >= self.min_qps
            and metrics.hit_rate >= self.min_hit_rate
            and metrics.miss_latency_ms >= self.min_miss_latency_ms
            and (not self.require_cross_process_reuse or metrics.cross_process_reuse)
        )


def should_enable_hybrid_cache(
    metrics: HybridCacheMetrics,
    policy: Optional[HybridCachePolicy] = None,
) -> bool:
    """Return whether metrics satisfy the hybrid cache activation policy."""
    return (policy or HybridCachePolicy()).should_enable(metrics)
