# Testing

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_METRICS_AGGREGATION.md](../03_METRICS_AGGREGATION.md)

### Unit Tests

```python
import pytest
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.metrics import MetricsAggregator


def test_aggregator_percentiles():
    """Verify percentile calculation."""
    aggregator = MetricsAggregator()

    # Record 100 metrics with known distribution
    for i in range(100):
        metrics = ResolutionMetrics(
            resolution_time_ms=float(i + 1),
            cache_hits=0,
            cache_misses=1,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
        )
        aggregator.record(metrics)

    summary = aggregator.summary()

    # Verify percentiles
    assert summary.p50_resolution_time_ms == pytest.approx(50.5, rel=1e-2)
    assert summary.p95_resolution_time_ms == pytest.approx(95.05, rel=1e-2)
    assert summary.p99_resolution_time_ms == pytest.approx(99.01, rel=1e-2)
```

### Integration Tests

```python
def test_batch_resolution_metrics(injector):
    """Verify metrics aggregation for batch resolution."""
    aggregator = MetricsAggregator()
    services = [ServiceA, ServiceB, ServiceC]

    for service_type in services:
        instance, metrics = injector.resolve_with_metrics(service_type)
        aggregator.record(metrics)

    summary = aggregator.summary()

    assert summary.total_operations == 3
    assert summary.avg_resolution_time_ms > 0
    assert 0.0 <= summary.avg_cache_hit_rate <= 1.0
```

---
