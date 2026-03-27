"""Metrics aggregation for batch resolution operations.

Responsibility: Aggregate resolution metrics across multiple operations.
Usage: Use to collect and summarize metrics from batch resolutions.
Boundary: No resolution logic; only metric aggregation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.injector.config import ResolutionMetrics

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MetricsAggregator',
    'AggregatedMetrics',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class AggregatedMetrics:
    """Aggregated resolution metrics across multiple operations.

    Attributes:
        total_operations (int): Total number of resolution operations.
        total_resolution_time_ms (float): Sum of all resolution times.
        total_cache_hits (int): Sum of all cache hits.
        total_cache_misses (int): Sum of all cache misses.
        total_dependencies_resolved (int): Sum of all dependencies resolved.
        total_compilation_time_ms (float): Sum of all compilation times.
        max_stack_depth (int): Maximum stack depth observed across all operations.
        max_graph_size (int): Maximum graph size observed across all operations.
        max_cache_pressure (float): Maximum cache pressure observed across all operations.
        max_singleton_count (int): Maximum singleton cache size observed.
        max_singletons_limit (Optional[int]): Maximum configured singleton limit observed.
        avg_resolution_time_ms (float): Average resolution time per operation.
        avg_cache_hit_rate (float): Average cache hit rate across all operations.
        p50_resolution_time_ms (float): 50th percentile (median) resolution time.
        p95_resolution_time_ms (float): 95th percentile resolution time.
        p99_resolution_time_ms (float): 99th percentile resolution time.
    """

    total_operations: int
    total_resolution_time_ms: float
    total_cache_hits: int
    total_cache_misses: int
    total_dependencies_resolved: int
    total_compilation_time_ms: float
    max_stack_depth: int
    max_graph_size: int
    max_cache_pressure: float
    max_singleton_count: int
    max_singletons_limit: Optional[int]
    avg_resolution_time_ms: float
    avg_cache_hit_rate: float
    p50_resolution_time_ms: float
    p95_resolution_time_ms: float
    p99_resolution_time_ms: float

    def to_dict(self) -> dict:
        """Serialize aggregated metrics to dictionary.

        Returns:
            dict: Dictionary with all aggregated metric values.
        """
        return {
            'total_operations': self.total_operations,
            'total_resolution_time_ms': self.total_resolution_time_ms,
            'total_cache_hits': self.total_cache_hits,
            'total_cache_misses': self.total_cache_misses,
            'total_dependencies_resolved': self.total_dependencies_resolved,
            'total_compilation_time_ms': self.total_compilation_time_ms,
            'max_stack_depth': self.max_stack_depth,
            'max_graph_size': self.max_graph_size,
            'max_cache_pressure': self.max_cache_pressure,
            'max_singleton_count': self.max_singleton_count,
            'max_singletons_limit': self.max_singletons_limit,
            'avg_resolution_time_ms': self.avg_resolution_time_ms,
            'avg_cache_hit_rate': self.avg_cache_hit_rate,
            'p50_resolution_time_ms': self.p50_resolution_time_ms,
            'p95_resolution_time_ms': self.p95_resolution_time_ms,
            'p99_resolution_time_ms': self.p99_resolution_time_ms,
        }


class MetricsAggregator:
    """Aggregator for collecting and summarizing resolution metrics.

    Collects metrics from multiple resolution operations and computes
    aggregate statistics including totals, averages, and percentiles.

    Examples:
        >>> aggregator = MetricsAggregator()
        >>> for service in services:
        ...     instance, metrics = resolve_with_metrics(injector, service)
        ...     aggregator.record(metrics)
        >>> summary = aggregator.summary()
        >>> _ = summary.p99_resolution_time_ms
        >>> _ = summary.avg_cache_hit_rate
    """

    def __init__(self) -> None:
        """Initialize metrics aggregator."""
        self._metrics: List[ResolutionMetrics] = []

    def record(self, metrics: ResolutionMetrics) -> None:
        """Record metrics from a resolution operation.

        Args:
            metrics (ResolutionMetrics): ResolutionMetrics from resolve_with_metrics().

        Examples:
            >>> aggregator = MetricsAggregator()
            >>> instance, metrics = resolve_with_metrics(injector, Service)
            >>> aggregator.record(metrics)
        """
        self._metrics.append(metrics)

    def reset(self) -> None:
        """Clear all recorded metrics.

        Examples:
            >>> aggregator = MetricsAggregator()
            >>> aggregator.record(metrics1)
            >>> aggregator.reset()
            >>> len(aggregator._metrics)
            0
        """
        self._metrics.clear()

    def count(self) -> int:
        """Get number of recorded metrics.

        Returns:
            int: Number of metrics recorded.

        Examples:
            >>> aggregator = MetricsAggregator()
            >>> aggregator.record(metrics1)
            >>> aggregator.record(metrics2)
            >>> aggregator.count()
            2
        """
        return len(self._metrics)

    def summary(self) -> AggregatedMetrics:
        """Compute aggregated metrics summary.

        Returns:
            AggregatedMetrics: Metrics summary with totals, averages, and percentiles.

        Raises:
            ValueError: If no metrics have been recorded.

        Examples:
            >>> aggregator = MetricsAggregator()
            >>> for service in services:
            ...     instance, metrics = resolve_with_metrics(injector, service)
            ...     aggregator.record(metrics)
            >>> summary = aggregator.summary()
            >>> _ = summary.total_operations
            >>> _ = summary.p99_resolution_time_ms
        """
        if not self._metrics:
            raise ValueError('No metrics recorded; call record() before summary()')

        # Compute totals
        total_ops = len(self._metrics)
        total_time = sum(m.resolution_time_ms for m in self._metrics)
        total_hits = sum(m.cache_hits for m in self._metrics)
        total_misses = sum(m.cache_misses for m in self._metrics)
        total_deps = sum(m.dependencies_resolved for m in self._metrics)
        total_compile = sum(m.compilation_time_ms for m in self._metrics)

        # Compute maximums
        max_depth = max(m.max_stack_depth for m in self._metrics)
        max_graph = max(m.graph_size for m in self._metrics)
        max_pressure = max(m.cache_pressure for m in self._metrics)
        max_singleton_count = max(m.singleton_count for m in self._metrics)
        limit_values = [m.max_singletons for m in self._metrics if m.max_singletons is not None]
        max_singletons_limit = max(limit_values) if limit_values else None

        # Compute averages
        avg_time = total_time / total_ops
        total_cache_ops = total_hits + total_misses
        avg_hit_rate = (total_hits / total_cache_ops) if total_cache_ops else 0.0

        # Compute percentiles from resolution times
        times = sorted(m.resolution_time_ms for m in self._metrics)
        p50 = _percentile(times, 50)
        p95 = _percentile(times, 95)
        p99 = _percentile(times, 99)

        return AggregatedMetrics(
            total_operations=total_ops,
            total_resolution_time_ms=total_time,
            total_cache_hits=total_hits,
            total_cache_misses=total_misses,
            total_dependencies_resolved=total_deps,
            total_compilation_time_ms=total_compile,
            max_stack_depth=max_depth,
            max_graph_size=max_graph,
            max_cache_pressure=max_pressure,
            max_singleton_count=max_singleton_count,
            max_singletons_limit=max_singletons_limit,
            avg_resolution_time_ms=avg_time,
            avg_cache_hit_rate=avg_hit_rate,
            p50_resolution_time_ms=p50,
            p95_resolution_time_ms=p95,
            p99_resolution_time_ms=p99,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _percentile(sorted_values: List[float], percentile: int) -> float:
    """Calculate percentile from sorted values.

    Args:
        sorted_values (List[float]): Sorted list of numeric values.
        percentile (int): Percentile to calculate (0-100).

    Returns:
        float: Value at the specified percentile.

    Examples:
        >>> _percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50)
        3.0
        >>> _percentile([1.0, 2.0, 3.0, 4.0], 95)
        3.85
    """
    if not sorted_values:
        return 0.0

    if len(sorted_values) == 1:
        return sorted_values[0]

    # Linear interpolation between closest ranks
    rank = (percentile / 100.0) * (len(sorted_values) - 1)
    lower_idx = int(rank)
    upper_idx = min(lower_idx + 1, len(sorted_values) - 1)
    fraction = rank - lower_idx

    lower_val = sorted_values[lower_idx]
    upper_val = sorted_values[upper_idx]

    return lower_val + fraction * (upper_val - lower_val)
