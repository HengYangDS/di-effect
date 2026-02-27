# Observability Dashboard Templates

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa ->
  Shu -> Yong)
- **Back**: [README.md](README.md)

Provide a minimal, reusable dashboard baseline for performance and reliability rollouts.

---

## Template A: Runtime Health (Core)

Required panels:

1. `resolution.latency.p50/p95/p99`
2. `resolution.throughput.rps`
3. `resolution.error_rate`
4. `cache.hit_ratio`
5. `resource.saturation` (thread/queue/memory pressure)

Recommended refresh: 30s (prod), 10s (staging).

---

## Template B: Benchmark Regression Gate

Required panels:

1. `benchmark.resolution.simple.median_ms`
2. `benchmark.resolution.deep.median_ms`
3. `benchmark.concurrency_graph.large_graph.median_ms`
4. `benchmark.concurrency_graph.singleton_contention.median_ms`
5. `benchmark.regression_ratio` (current vs baseline)

Suggested alerting thresholds:

- Warning: `regression_ratio > 0.15`
- Critical: `regression_ratio > 0.20`

---

## Template C: Trace/Hook Alignment (ADR-015)

Required dimensions:

- `span.name`
- `service.name`
- `injector.scope`
- `dependency.key`
- `result.channel` (`exception`/`result`)

Use stable naming to keep cross-environment dashboards comparable.

---

## Provisioned Dashboards (Grafana)

Grafana provisioning is wired under `tools/monitoring/grafana/dashboards/`.

- Template A: `tools/monitoring/grafana/dashboards/runtime_health.json`
- Template B: `tools/monitoring/grafana/dashboards/benchmark_regression.json`
- Template C: `tools/monitoring/grafana/dashboards/trace_hook_alignment.json`
- Provisioning file: `tools/monitoring/grafana/dashboards/dashboards.yml`

See `tools/monitoring/docker-compose.monitoring.yml` for the stack definition.

---

## Rollout Checklist

- [ ] Template A deployed for core runtime.
- [ ] Template B connected to benchmark baseline compare output.
- [ ] Template C validated against sampled traces in staging.
- [ ] Alert owner and escalation chain documented in runbook.
