# API Reference

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_METRICS_AGGREGATION.md](../03_METRICS_AGGREGATION.md)

### MetricsAggregator

#### Constructor

```python
aggregator = MetricsAggregator()
```

Initialize a new metrics aggregator.

#### Methods

##### `record(metrics: ResolutionMetrics) -> None`

Record metrics from a resolution operation.

```python
instance, metrics = injector.resolve_with_metrics(Service)
aggregator.record(metrics)
```

##### `summary() -> AggregatedMetrics`

Compute aggregated statistics.

**Raises**: `ValueError` if no metrics have been recorded.

```python
summary = aggregator.summary()
summary.total_operations  # 10
summary.p99_resolution_time_ms  # 15.5
```

##### `count() -> int`

Get number of recorded metrics.

```python
aggregator.count()  # 10
```

##### `reset() -> None`

Clear all recorded metrics.

```python
aggregator.reset()
aggregator.count()  # 0
```

### AggregatedMetrics

Immutable dataclass containing aggregated statistics.

#### Attributes

| Attribute                     | Type            | Description                                 |
| ----------------------------- | --------------- | ------------------------------------------- |
| `total_operations`            | `int`           | Total number of resolution operations       |
| `total_resolution_time_ms`    | `float`         | Sum of all resolution times                 |
| `total_cache_hits`            | `int`           | Sum of all cache hits                       |
| `total_cache_misses`          | `int`           | Sum of all cache misses                     |
| `total_dependencies_resolved` | `int`           | Sum of all dependencies resolved            |
| `total_compilation_time_ms`   | `float`         | Sum of all compilation times                |
| `max_stack_depth`             | `int`           | Maximum stack depth observed                |
| `max_graph_size`              | `int`           | Maximum graph size observed                 |
| `max_cache_pressure`          | `float`         | Maximum cache pressure observed (0.0-1.0)   |
| `max_singleton_count`         | `int`           | Maximum singleton cache size observed       |
| `max_singletons_limit`        | `int` or `None` | Maximum configured singleton limit observed |
| `avg_resolution_time_ms`      | `float`         | Average resolution time per operation       |
| `avg_cache_hit_rate`          | `float`         | Average cache hit rate (0.0-1.0)            |
| `p50_resolution_time_ms`      | `float`         | 50th percentile (median) resolution time    |
| `p95_resolution_time_ms`      | `float`         | 95th percentile resolution time             |
| `p99_resolution_time_ms`      | `float`         | 99th percentile resolution time             |

#### Methods (continued)

##### `to_dict() -> dict`

Serialize metrics to dictionary for logging/storage.

```python
summary = aggregator.summary()
data = summary.to_dict()

import json

json.dumps(data, indent=2)
```

Example output:

```json
{
  "total_operations": 100,
  "total_resolution_time_ms": 523.5,
  "total_cache_hits": 85,
  "total_cache_misses": 15,
  "total_dependencies_resolved": 100,
  "total_compilation_time_ms": 42.3,
  "max_stack_depth": 12,
  "max_graph_size": 1523,
  "max_cache_pressure": 0.34,
  "max_singleton_count": 950,
  "max_singletons_limit": 10000,
  "avg_resolution_time_ms": 5.235,
  "avg_cache_hit_rate": 0.85,
  "p50_resolution_time_ms": 3.2,
  "p95_resolution_time_ms": 12.8,
  "p99_resolution_time_ms": 18.5
}
```

---
