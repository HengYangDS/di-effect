# Monitoring Integration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Guides Index](README.md)

## Overview

Observability is implemented through core hook events (ADR-027). di-effect ships three hook-based
integrations in di-effect-observability:

- **Prometheus metrics** via `MetricsPlugin` (optional `prometheus-client`).
- **OpenTelemetry traces + metrics** via `OpenTelemetryPlugin` (optional OTel API/SDK).
- **Structured logs** via `StructuredLoggingPlugin` (optional structlog or stdlib).

For Datadog, CloudWatch, or other backends, route via OpenTelemetry exporters or write a custom hook
plugin.

______________________________________________________________________

## Prometheus Metrics (MetricsPlugin)

Install:

```bash
pip install -e "packages/di-effect-observability[metrics]"
```

Register the plugin:

```python
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.metrics import MetricsPlugin

hooks = get_global_hooks()
hooks.register(MetricsPlugin())
```

Expose a metrics endpoint (example FastAPI):

```python
from fastapi import FastAPI
from prometheus_client import make_asgi_app

app = FastAPI()
app.mount("/metrics", make_asgi_app())
```

Metrics emitted:

- `di_dependency_calls_total{dependency, status}`
- `di_dependency_duration_ms_bucket{dependency, status}`
- `di_computation_calls_total{computation, status}`
- `di_computation_duration_ms_bucket{computation, status}`

Example PromQL:

```promql
# P99 dependency resolution latency
histogram_quantile(0.99, rate(di_dependency_duration_ms_bucket[5m]))

# Dependency error rate
sum(rate(di_dependency_calls_total{status="error"}[5m]))
  /
sum(rate(di_dependency_calls_total{status=~"success|error"}[5m]))
```

______________________________________________________________________

## OpenTelemetry (OpenTelemetryPlugin)

Install:

```bash
pip install -e "packages/di-effect-observability[otel]"
```

Register:

```python
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

hooks = get_global_hooks()
hooks.register(OpenTelemetryPlugin(service_name="di-effect-core"))
```

Notes:

- Configure exporters and the SDK in your app (OTLP, Jaeger, etc).
- Plugin emits spans for `di.resolve.*`, `di.computation.*`, and scope events.
- Use OTel exporters to forward to Datadog, CloudWatch, or other backends.

______________________________________________________________________

## Structured Logging (StructuredLoggingPlugin)

Install:

```bash
pip install -e "packages/di-effect-observability[logging]"
```

Register:

```python
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.logging import StructuredLoggingPlugin

hooks = get_global_hooks()
hooks.register(StructuredLoggingPlugin())
```

______________________________________________________________________

## Grafana Dashboard (Prometheus)

Example panels:

- Dependency latency (P50/P95/P99):
  `histogram_quantile(0.99, rate(di_dependency_duration_ms_bucket[5m]))`
- Dependency error rate:
  `sum(rate(di_dependency_calls_total{status="error"}[5m])) / sum(rate(di_dependency_calls_total{status=~"success|error"}[5m]))`
- Computation latency: `histogram_quantile(0.95, rate(di_computation_duration_ms_bucket[5m]))`

______________________________________________________________________

## Alert Rules

```yaml
groups:
  - name: di_effect_hooks
    interval: 30s
    rules:
      - alert: HighDependencyLatencyP99
        expr: histogram_quantile(0.99, rate(di_dependency_duration_ms_bucket[5m])) > 100
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High dependency resolution latency"
          description: "P99 dependency latency is {{ $value }} ms"
      - alert: HighDependencyErrorRate
        expr: sum(rate(di_dependency_calls_total{status="error"}[5m])) / sum(rate(di_dependency_calls_total{status=~"success|error"}[5m])) > 0.05
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High dependency error rate"
          description: "Dependency error rate is {{ $value | humanizePercentage }}"
```

______________________________________________________________________

## Best Practices

- Prefer hook plugins over ad-hoc metrics in business code.
- Keep labels low-cardinality (dependency/computation names can be high-cardinality; consider
  sampling or grouping when needed).
- Treat observability as optional: hooks must never raise.

______________________________________________________________________

## See Also

- [Benchmark Guide](benchmarks.md)
- [Hook Contracts](../../adr/accepted/adr-027-hook-contracts.md)
