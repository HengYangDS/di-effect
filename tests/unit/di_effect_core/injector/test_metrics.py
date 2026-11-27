"""Tests for metrics aggregation."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.injector.metrics import MetricsAggregator
from di_effect_core.injector.resolution_metrics import ResolutionMetrics

# ============================================================================
# Tests
# ============================================================================


def test_metrics_aggregator_empty_raises() -> None:
    """Verify summary() raises when no metrics recorded."""
    aggregator = MetricsAggregator()

    with pytest.raises(ValueError, match="No metrics recorded"):
        aggregator.summary()


def test_metrics_aggregator_single_metric() -> None:
    """Verify aggregation with single metric."""
    aggregator = MetricsAggregator()

    metrics = ResolutionMetrics(
        resolution_time_ms=10.5,
        cache_hits=5,
        cache_misses=2,
        dependencies_resolved=7,
        compilation_time_ms=1.5,
        max_stack_depth=3,
        graph_size=100,
        cache_pressure=0.15,
        singleton_count=12,
        max_singletons=100,
    )
    aggregator.record(metrics)

    summary = aggregator.summary()

    assert summary.total_operations == 1
    assert summary.total_resolution_time_ms == 10.5
    assert summary.total_cache_hits == 5
    assert summary.total_cache_misses == 2
    assert summary.total_dependencies_resolved == 7
    assert summary.total_compilation_time_ms == 1.5
    assert summary.max_stack_depth == 3
    assert summary.max_graph_size == 100
    assert summary.max_cache_pressure == 0.15
    assert summary.max_singleton_count == 12
    assert summary.max_singletons_limit == 100
    assert summary.avg_resolution_time_ms == 10.5
    assert summary.avg_cache_hit_rate == pytest.approx(5 / 7, rel=1e-6)
    assert summary.p50_resolution_time_ms == 10.5
    assert summary.p95_resolution_time_ms == 10.5
    assert summary.p99_resolution_time_ms == 10.5


def test_metrics_aggregator_multiple_metrics() -> None:
    """Verify aggregation with multiple metrics."""
    aggregator = MetricsAggregator()

    # Record 5 metrics with varying values
    metrics_list = [
        ResolutionMetrics(
            resolution_time_ms=1.0,
            cache_hits=10,
            cache_misses=0,
            dependencies_resolved=10,
            compilation_time_ms=0.5,
            max_stack_depth=2,
            graph_size=50,
            cache_pressure=0.10,
            singleton_count=10,
            max_singletons=100,
        ),
        ResolutionMetrics(
            resolution_time_ms=2.0,
            cache_hits=8,
            cache_misses=2,
            dependencies_resolved=10,
            compilation_time_ms=0.3,
            max_stack_depth=3,
            graph_size=75,
            cache_pressure=0.20,
            singleton_count=20,
            max_singletons=200,
        ),
        ResolutionMetrics(
            resolution_time_ms=5.0,
            cache_hits=5,
            cache_misses=5,
            dependencies_resolved=10,
            compilation_time_ms=1.0,
            max_stack_depth=5,
            graph_size=100,
            cache_pressure=0.30,
            singleton_count=30,
            max_singletons=150,
        ),
        ResolutionMetrics(
            resolution_time_ms=10.0,
            cache_hits=2,
            cache_misses=8,
            dependencies_resolved=10,
            compilation_time_ms=2.0,
            max_stack_depth=7,
            graph_size=150,
            cache_pressure=0.40,
            singleton_count=40,
            max_singletons=None,
        ),
        ResolutionMetrics(
            resolution_time_ms=20.0,
            cache_hits=0,
            cache_misses=10,
            dependencies_resolved=10,
            compilation_time_ms=3.0,
            max_stack_depth=10,
            graph_size=200,
            cache_pressure=0.50,
            singleton_count=50,
            max_singletons=120,
        ),
    ]

    for m in metrics_list:
        aggregator.record(m)

    summary = aggregator.summary()

    # Verify totals
    assert summary.total_operations == 5
    assert summary.total_resolution_time_ms == 38.0  # 1+2+5+10+20
    assert summary.total_cache_hits == 25  # 10+8+5+2+0
    assert summary.total_cache_misses == 25  # 0+2+5+8+10
    assert summary.total_dependencies_resolved == 50  # 10*5
    assert summary.total_compilation_time_ms == 6.8  # 0.5+0.3+1.0+2.0+3.0

    # Verify maximums
    assert summary.max_stack_depth == 10
    assert summary.max_graph_size == 200
    assert summary.max_cache_pressure == 0.50
    assert summary.max_singleton_count == 50
    assert summary.max_singletons_limit == 200

    # Verify averages
    assert summary.avg_resolution_time_ms == pytest.approx(7.6, rel=1e-6)  # 38/5
    assert summary.avg_cache_hit_rate == pytest.approx(0.5, rel=1e-6)  # 25/50

    # Verify percentiles (sorted times: [1, 2, 5, 10, 20])
    assert summary.p50_resolution_time_ms == pytest.approx(5.0, rel=1e-6)
    assert summary.p95_resolution_time_ms == pytest.approx(18.0, rel=1e-6)  # 10 + 0.95*(20-10)
    assert summary.p99_resolution_time_ms == pytest.approx(19.6, rel=1e-6)  # 10 + 0.99*(20-10)


def test_metrics_aggregator_count() -> None:
    """Verify count() returns number of recorded metrics."""
    aggregator = MetricsAggregator()

    assert aggregator.count() == 0

    aggregator.record(
        ResolutionMetrics(
            resolution_time_ms=1.0,
            cache_hits=0,
            cache_misses=1,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
        )
    )
    assert aggregator.count() == 1

    aggregator.record(
        ResolutionMetrics(
            resolution_time_ms=2.0,
            cache_hits=0,
            cache_misses=1,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
        )
    )
    assert aggregator.count() == 2


def test_metrics_aggregator_reset() -> None:
    """Verify reset() clears recorded metrics."""
    aggregator = MetricsAggregator()

    aggregator.record(
        ResolutionMetrics(
            resolution_time_ms=1.0,
            cache_hits=0,
            cache_misses=1,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
        )
    )
    assert aggregator.count() == 1

    aggregator.reset()
    assert aggregator.count() == 0

    with pytest.raises(ValueError, match="No metrics recorded"):
        aggregator.summary()


def test_aggregated_metrics_to_dict() -> None:
    """Verify AggregatedMetrics serialization."""
    aggregator = MetricsAggregator()

    aggregator.record(
        ResolutionMetrics(
            resolution_time_ms=5.0,
            cache_hits=3,
            cache_misses=2,
            dependencies_resolved=5,
            compilation_time_ms=1.0,
            max_stack_depth=4,
            graph_size=150,
            cache_pressure=0.25,
            singleton_count=15,
            max_singletons=300,
        )
    )

    summary = aggregator.summary()
    data = summary.to_dict()

    assert data["total_operations"] == 1
    assert data["total_resolution_time_ms"] == 5.0
    assert data["total_cache_hits"] == 3
    assert data["total_cache_misses"] == 2
    assert data["total_dependencies_resolved"] == 5
    assert data["total_compilation_time_ms"] == 1.0
    assert data["max_stack_depth"] == 4
    assert data["max_graph_size"] == 150
    assert data["max_cache_pressure"] == 0.25
    assert data["max_singleton_count"] == 15
    assert data["max_singletons_limit"] == 300
    assert data["avg_resolution_time_ms"] == 5.0
    assert data["avg_cache_hit_rate"] == pytest.approx(0.6, rel=1e-6)
    assert data["p50_resolution_time_ms"] == 5.0
    assert data["p95_resolution_time_ms"] == 5.0
    assert data["p99_resolution_time_ms"] == 5.0


def test_metrics_aggregator_zero_cache_operations() -> None:
    """Verify avg_cache_hit_rate handles zero cache operations."""
    aggregator = MetricsAggregator()

    # Metrics with no cache hits or misses
    aggregator.record(
        ResolutionMetrics(
            resolution_time_ms=1.0,
            cache_hits=0,
            cache_misses=0,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
        )
    )

    summary = aggregator.summary()
    assert summary.avg_cache_hit_rate == 0.0


def test_percentile_edge_cases() -> None:
    """Verify percentile calculation edge cases."""
    from di_effect_core.injector.metrics import _percentile

    # Empty list
    assert _percentile([], 50) == 0.0

    # Single value
    assert _percentile([5.0], 50) == 5.0
    assert _percentile([5.0], 99) == 5.0

    # Two values
    assert _percentile([1.0, 10.0], 0) == 1.0
    assert _percentile([1.0, 10.0], 50) == pytest.approx(5.5, rel=1e-6)
    assert _percentile([1.0, 10.0], 100) == 10.0

    # Three values
    assert _percentile([1.0, 2.0, 3.0], 50) == 2.0

    # Five values (linear interpolation)
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert _percentile(values, 0) == 1.0
    assert _percentile(values, 25) == 2.0
    assert _percentile(values, 50) == 3.0
    assert _percentile(values, 75) == 4.0
    assert _percentile(values, 100) == 5.0
