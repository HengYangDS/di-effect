# Observability Dashboard Templates

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Guides Index](README.md)
- **Back**: [Guides - Performance](README.md)

Provide a minimal, reusable dashboard baseline for performance and reliability rollouts.

## Template A: Runtime Health (Core)

Required panels:

1. `resolution.latency.p50/p95/p99`
1. `resolution.throughput.rps`
1. `resolution.error_rate`
1. `cache.hit_ratio`
1. `resource.saturation` (thread/queue/memory pressure)

Recommended refresh: 30s (prod), 10s (staging).

______________________________________________________________________

## Template B: Benchmark Regression Gate

Required panels:

1. `benchmark.resolution.simple.median_ms`
1. `benchmark.resolution.deep.median_ms`
1. `benchmark.concurrency_graph.large_graph.median_ms`
1. `benchmark.concurrency_graph.singleton_contention.median_ms`
1. `benchmark.regression_ratio` (current vs baseline)

Suggested alerting thresholds:

- Warning: `regression_ratio > 0.15`
- Critical: `regression_ratio > 0.20`

______________________________________________________________________

## Template C: Trace/Hook Alignment ([ADR-015](../../adr/accepted/adr-015-opentelemetry.md))

Required dimensions:

- `span.name`
- `service.name`
- `injector.scope`
- `dependency.key`
- `result.channel` (`exception`/`result`)

Use stable naming to keep cross-environment dashboards comparable.

______________________________________________________________________

## Provisioned Dashboards (Grafana)

Grafana provisioning is wired through
[`dashboards.yml`](../../../tools/monitoring/grafana/dashboards/dashboards.yml) and the tracked
dashboard JSON files below.

- Template A:
  [`runtime_health.json`](../../../tools/monitoring/grafana/dashboards/runtime_health.json)
- Template B:
  [`benchmark_regression.json`](../../../tools/monitoring/grafana/dashboards/benchmark_regression.json)
- Template C:
  [`trace_hook_alignment.json`](../../../tools/monitoring/grafana/dashboards/trace_hook_alignment.json)
- Provisioning file:
  [`dashboards.yml`](../../../tools/monitoring/grafana/dashboards/dashboards.yml)

See
[`tools/monitoring/docker-compose.monitoring.yml`](../../../tools/monitoring/docker-compose.monitoring.yml)
for the stack definition.

______________________________________________________________________

## Rollout Checklist

- [ ] Template A deployed for core runtime.
- [ ] Template B connected to benchmark baseline compare output.
- [ ] Template C validated against sampled traces in staging.
- [ ] Alert owner and escalation chain documented in runbook.
