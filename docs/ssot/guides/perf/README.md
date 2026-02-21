# Guides - Performance

- **Status**: Active
- **Last Updated**: 2026-02-19
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)
- **Back**: [../README.md](../README.md)

## Overview

Performance guides cover benchmarking, resource limits, and observability for production deployments.

**Philosophy**: Use standard tooling (pytest-benchmark) and clear separation of concerns (tests / tools / data / docs).

______________________________________________________________________

## Documents

### 01. Benchmarks

**[01_BENCHMARKS.md](01_BENCHMARKS.md)**: Performance benchmarking guide

- **Writing benchmarks**: pytest + pytest-benchmark patterns
- **Running benchmarks**: pytest commands and options
- **Managing baselines**: Versioned baseline snapshots
- **Regression detection**: Automated comparison tools
- **CI integration**: Fail builds on regressions

**Implementation**: `tests/benchmarks/`

### 02. Resource Limits

**[02_RESOURCE_LIMITS_TUNING.md](02_RESOURCE_LIMITS_TUNING.md)**: Production resource configuration

- **Environment variables**: Manual mapping into `DIConfig`
- **Programmatic configuration**: `DIConfig`
- **Tuning strategies**: Per-limit optimization guide
- **Deployment profiles**: Conservative, high-scale, serverless
- **Monitoring thresholds**: Alerting patterns

**Implementation**: `packages/di-effect-core/src/di_effect_core/injector/config.py`

### 03. Metrics Aggregation

**[03_METRICS_AGGREGATION.md](03_METRICS_AGGREGATION.md)**: Statistical metrics analysis

- **MetricsAggregator API**: Batch metrics collection
- **Percentiles**: P50/P95/P99 calculations
- **Aggregation patterns**: Request-scoped, time-windowed
- **Regression detection**: Performance anomaly detection
- **Monitoring integration**: Prometheus, Datadog export

**Implementation**: `packages/di-effect-core/src/di_effect_core/injector/metrics.py`

### 04. CI Integration

**[04_CI_INTEGRATION.md](04_CI_INTEGRATION.md)**: CI/CD pipeline integration

- **GitHub Actions**: Automated benchmark runs
- **GitLab CI**: Pipeline configuration
- **Jenkins**: Jenkinsfile examples
- **Regression detection**: Fail builds on performance regressions
- **Baseline management**: Automated baseline updates

**Tools**: GitHub Actions, GitLab CI, Jenkins

### 05. Monitoring Integration

**[05_MONITORING_INTEGRATION.md](05_MONITORING_INTEGRATION.md)**: Production monitoring

- **Prometheus**: Metrics export and queries
- **Datadog**: Custom metrics and dashboards
- **CloudWatch**: AWS integration
- **Grafana**: Dashboard templates
- **Alerting**: Performance alert rules

**Platforms**: Prometheus, Datadog, CloudWatch, Grafana

### 06. Troubleshooting

**[06_TROUBLESHOOTING.md](06_TROUBLESHOOTING.md)**: Performance issue diagnosis

- **Common issues**: Slow resolution, low cache hits, memory growth
- **Diagnosis tools**: Metrics analysis, profiling
- **Solutions**: Step-by-step fixes
- **Debugging**: Logging, profiling, memory analysis
- **Performance checklist**: Production readiness

**Use Case**: Problem solving, optimization

______________________________________________________________________

## Quick Start

### Run Benchmarks

```bash
# Run all benchmarks
pytest tests/benchmarks/ -v

# Save results for comparison
pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json

# Compare against baseline
python -m scripts.benchmarks.compare
```

### Configure Resource Limits

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.core import Injector

# Production configuration
config = DIConfig(
    limits=ResourceLimits(
        max_resolution_depth=150,
        max_graph_size=20000,
        max_singletons=20000,
        factory_timeout_ms=8000,
    )
)
injector = Injector(config=config)
```

### Aggregate Metrics

```python
from di_effect_core.injector.metrics import MetricsAggregator

aggregator = MetricsAggregator()
for service in services:
    instance, metrics = injector.resolve_with_metrics(service)
    aggregator.record(metrics)

summary = aggregator.summary()
print(f"P99 latency: {summary.p99_resolution_time_ms:.2f}ms")
```

______________________________________________________________________

## Directory Structure

### Tests

```
tests/benchmarks/              # Benchmark tests
|-- conftest.py                # Shared fixtures
|-- test_compilation.py        # Compilation benchmarks
|-- test_cache.py              # Cache performance
`-- test_resolution.py         # Resolution performance
```

### Tools

```
scripts/benchmarks/            # Benchmark utilities
|-- baseline.py                # Manage baseline snapshots
`-- compare.py                 # Regression detection
```

### Data

```
var/benchmarks/                # Generated data (gitignored)
|-- .baseline/                 # Versioned baselines
|   |-- 0001_initial.json
|   |-- current.json           # Pointer to active baseline (symlink or copy)
|   `-- current.txt            # Active baseline name
`-- latest.json                # Latest run results
```

______________________________________________________________________

## Design Principles

### 1. Standard Tooling

- Use pytest-benchmark (industry standard)
- No custom benchmark runners
- Standard JSON output format

### 2. Separation of Concerns

- Tests in `tests/benchmarks/`
- Tools in `scripts/benchmarks/`
- Data in `var/benchmarks/`
- Docs in `docs/ssot/guides/perf/`

### 3. Versioned Baselines

- Baseline snapshots: `var/benchmarks/.baseline/NNNN_name.json`
- Current baseline: symlink or copy to active snapshot
- Historical tracking for trend analysis

### 4. CI-Friendly

- Exit codes for regression detection
- Configurable thresholds
- JSON output for automation

______________________________________________________________________

## Performance Targets

| Aspect              | Target | Benchmark                                                         |
| ------------------- | ------ | ----------------------------------------------------------------- |
| Compilation speedup | 3x     | `test_compilation_with_cache` vs `test_compilation_without_cache` |
| Cache speedup       | 20x    | `test_singleton_cache_hits` vs `test_transient_no_cache`          |
| Simple resolution   | < 5ms  | `test_simple_resolution` (2-level graph)                          |
| Deep resolution     | < 10ms | `test_deep_resolution` (10-level graph)                           |
| Wide resolution     | < 8ms  | `test_wide_resolution` (10 dependencies)                          |

______________________________________________________________________

## See Also

- [pytest-benchmark documentation](https://pytest-benchmark.readthedocs.io/)
- [Resource Limits ADR](../../adr/ADR-036-RESOURCE_LIMITS_PLACEMENT.md)
- [Observability Strategy ADR](../../adr/ADR-011-OBSERVABILITY_STRATEGY.md)
