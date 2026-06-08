# Guides - Performance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: This document
- **Back**: [Guides Index](../README.md)

## Overview

Performance guides cover benchmarking, resource limits, and observability for production
deployments.

**Philosophy**: Use standard tooling (pytest-benchmark) and clear separation of concerns (tests /
tools / data / docs).

Perf observability for developer workflows (policy/tests) is tracked under `var/reports/perf/`
(local, gitignored). Use these baselines to spot regressions in gate runtime.

---

## Documents

Large documents are split into section folders that share the parent file name (without `.md`). Use
the parent file as the entry point.

### Benchmarks

**[Benchmark Guide](benchmarks.md)**: Performance benchmarking guide

- **Writing benchmarks**: pytest + pytest-benchmark patterns
- **Running benchmarks**: pytest commands and options
- **Managing baselines**: Versioned baseline snapshots
- **Regression detection**: Automated comparison tools
- **CI integration**: Fail builds on regressions

**Implementation**: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)

**Fixture source**: [`tests/benchmarks/conftest.py`](../../../tests/benchmarks/conftest.py)

### Resource Limits

**[Resource Limits Tuning Guide](resource-limits-tuning.md)**: Production resource configuration

- **Environment variables**: Manual mapping into `DIConfig`
- **Programmatic configuration**: `DIConfig`
- **Tuning strategies**: Per-limit optimization guide
- **Deployment profiles**: Conservative, high-scale, serverless
- **Monitoring thresholds**: Alerting patterns

**Implementation**:
[`packages/di-effect-core/src/di_effect_core/injector/config.py`][config-injector]

### Metrics Aggregation

**[Metrics Aggregation Guide](#metrics-aggregation)**: Statistical metrics analysis

- **MetricsAggregator API**: Batch metrics collection
- **Percentiles**: P50/P95/P99 calculations
- **Aggregation patterns**: Request-scoped, time-windowed
- **Regression detection**: Performance anomaly detection
- **Monitoring integration**: Prometheus, Datadog export

**Implementation**:
[`packages/di-effect-core/src/di_effect_core/injector/metrics.py`][implementation-injector-metrics]

### CI Integration

**[CI Integration for Benchmarks](#ci-integration)**: CI/CD pipeline integration

- **GitHub Actions**: Automated benchmark runs
- **GitLab CI**: Pipeline configuration
- **Jenkins**: Jenkinsfile examples
- **Regression detection**: Fail builds on performance regressions
- **Baseline management**: Automated baseline updates

**Tools**: GitHub Actions, GitLab CI, Jenkins

### Monitoring Integration

**[Monitoring Integration](#monitoring-integration)**: Production monitoring

- **Prometheus**: Metrics export and queries
- **Datadog**: Custom metrics and dashboards
- **CloudWatch**: AWS integration
- **Grafana**: Dashboard templates
- **Alerting**: Performance alert rules

**Platforms**: Prometheus, Datadog, CloudWatch, Grafana

### Troubleshooting

**[Performance Troubleshooting Guide](troubleshooting.md)**: Performance issue diagnosis

- **Common issues**: Slow resolution, low cache hits, memory growth
- **Diagnosis tools**: Metrics analysis, profiling
- **Solutions**: Step-by-step fixes
- **Debugging**: Logging, profiling, memory analysis
- **Performance checklist**: Production readiness

**Use Case**: Problem solving, optimization

### Dashboard Templates

**[Observability Dashboard Templates](#dashboard-templates)**: Standard observability dashboard
starter pack

- **Golden panels**: latency, throughput, errors, saturation
- **Trace alignment**: span names and attributes for ADR-015
- **Alert hooks**: baseline thresholds and escalation hints
- **Rollout checklist**: from local validation to production handoff

**Scope**: Prometheus/OpenTelemetry/Grafana-compatible layouts

---

## Quick Start

### Run Benchmarks

```bash
# Run all benchmarks
di-effect test benchmarks -- -v

# Save results for comparison
di-effect test benchmarks

# Compare against baseline
di-effect test benchmark compare
```

### Configure Resource Limits

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.variants.core import Injector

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
import logging

from di_effect_core.injector.metrics import MetricsAggregator

logger = logging.getLogger(__name__)

aggregator = MetricsAggregator()
for service in services:
    instance, metrics = injector.resolve_with_metrics(service)
    aggregator.record(metrics)

summary = aggregator.summary()
logger.info("P99 latency: %.2fms", summary.p99_resolution_time_ms)
```

---

## Directory Structure

### Tests

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/benchmarks"]
  Tests --> Conftest["conftest.py"]
  Tests --> TestComp["test_comp.py"]
  Tests --> TestConc["test_conc_graph.py"]
  Tests --> TestCache["test_cache.py"]
  Tests --> TestRes["test_res.py"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Tests,Conftest,TestComp,TestConc,TestCache,TestRes step
```

Note: `test_comp.py` maps to `test_compilation.py`; `test_conc_graph.py` maps to
`test_concurrency_graph.py`; `test_res.py` maps to `test_resolution.py`.

### Tools

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Benchmarks["di-effect test benchmark"]
  Benchmarks --> Baseline["baseline"]
  Benchmarks --> Compare["compare"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Benchmarks,Baseline,Compare step
```

### Data

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Var["var/benchmarks"]
  Var --> BaselineDir[".baseline"]
  BaselineDir --> BaselineInit["0001_initial.json"]
  BaselineDir --> BaselineCur["current.json"]
  BaselineDir --> BaselineTxt["current.txt"]
  Var --> Latest["latest.json"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Var,BaselineDir,BaselineInit,BaselineCur,BaselineTxt,Latest step
```

---

## Design Principles

### Standard Tooling

- Use pytest-benchmark (industry standard)
- No custom benchmark runners
- Standard JSON output format

### Separation of Concerns

- Tests in [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)
- Tools in `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py`
  ([implementation][proof-benchmark-baseline-implementation]) and
  `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py`
  ([implementation][proof-benchmark-compare-implementation])
- Data in `var/benchmarks/`
- Docs in [`docs/guides/perf/README.md`](README.md)

### Versioned Baselines

- Baseline snapshots: `var/benchmarks/.baseline/NNNN_name.json`
- Current baseline: symlink or copy to active snapshot
- Historical tracking for trend analysis

### CI-Friendly

- Exit codes for regression detection
- Configurable thresholds
- JSON output for automation

---

## Performance Targets

| Aspect              | Target | Benchmark                                                         |
| ------------------- | ------ | ----------------------------------------------------------------- |
| Compilation speedup | 3x     | `test_compilation_with_cache` vs `test_compilation_without_cache` |
| Cache speedup       | 20x    | `test_singleton_cache_hits` vs `test_transient_no_cache`          |
| Simple resolution   | < 5ms  | `test_simple_resolution` (2-level graph)                          |
| Deep resolution     | < 10ms | `test_deep_resolution` (10-level graph)                           |
| Wide resolution     | < 8ms  | `test_wide_resolution` (10 dependencies)                          |

---

## See Also

- [pytest-benchmark documentation](https://pytest-benchmark.readthedocs.io/en/latest/)
- [Resource Limits ADR][adr-resource-limits]
- [Observability Strategy ADR][adr-observability]

[adr-observability]: ../../decisions/adr/accepted/adr-011-observability-strategy.md
[adr-resource-limits]: ../../decisions/adr/accepted/adr-036-resource-limits-placement.md
[config-injector]: ../../../packages/di-effect-core/src/di_effect_core/injector/config.py
[implementation-injector-metrics]: ../../../packages/di-effect-core/src/di_effect_core/injector/metrics.py
[proof-benchmark-baseline-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py
[proof-benchmark-compare-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py
