# Monitoring Integration

- **Status**: Active
- **Last Updated**: 2026-02-20
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md)

______________________________________________________________________

## Overview

Export performance metrics to monitoring systems (Prometheus, Datadog, CloudWatch) for production observability.

______________________________________________________________________

## Prometheus Integration

### Metrics Exporter

```python
# packages/di-effect-observability/src/di_effect_observability/prometheus.py
from prometheus_client import Counter, Histogram, Gauge
from di_effect_core.injector.metrics import MetricsAggregator
from di_effect_core.injector.config import ResolutionMetrics

# Define metrics
resolution_duration = Histogram(
    'di_effect_resolution_duration_seconds',
    'Time spent resolving dependencies',
    ['service_name', 'success'],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
)

cache_hits = Counter(
    'di_effect_cache_hits_total',
    'Total cache hits',
    ['cache_type']
)

cache_misses = Counter(
    'di_effect_cache_misses_total',
    'Total cache misses',
    ['cache_type']
)

graph_size = Gauge(
    'di_effect_graph_size',
    'Current dependency graph size'
)

singleton_cache_size = Gauge(
    'di_effect_singleton_cache_size',
    'Current singleton cache size'
)

compilation_duration = Histogram(
    'di_effect_compilation_duration_seconds',
    'Time spent compiling dependency graph',
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0)
)

def record_resolution(metrics: ResolutionMetrics, service_name: str, success: bool):
    """Record resolution metrics to Prometheus."""
    resolution_duration.labels(
        service_name=service_name,
        success=str(success)
    ).observe(metrics.resolution_time_ms / 1000.0)

    cache_hits.labels(cache_type='singleton').inc(metrics.cache_hits)
    cache_misses.labels(cache_type='singleton').inc(metrics.cache_misses)

    if metrics.graph_size > 0:
        graph_size.set(metrics.graph_size)

    if metrics.singleton_count > 0:
        singleton_cache_size.set(metrics.singleton_count)

    if metrics.compilation_time_ms > 0:
        compilation_duration.observe(metrics.compilation_time_ms / 1000.0)
```

### FastAPI Integration

```python
# Example: FastAPI app with Prometheus metrics
from fastapi import FastAPI
from prometheus_client import make_asgi_app

app = FastAPI()

# Mount Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

@app.get("/api/service")
async def get_service():
    # Resolve with metrics
    service, metrics = injector.resolve_with_metrics(MyService)

    # Record to Prometheus
    record_resolution(metrics, "MyService", success=True)

    return service.process()
```

### Prometheus Config

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'di-effect-app'
    scrape_interval: 15s
    static_configs:
    - targets: ['localhost:8000']
    metrics_path: '/metrics'
```

### Example Queries

```promql
# P99 resolution latency
histogram_quantile(0.99,
  rate(di_effect_resolution_duration_seconds_bucket[5m])
)

# Cache hit rate
sum(rate(di_effect_cache_hits_total[5m]))
  /
(sum(rate(di_effect_cache_hits_total[5m]))
  + sum(rate(di_effect_cache_misses_total[5m])))

# Compilation rate
rate(di_effect_compilation_duration_seconds_count[5m])
```

______________________________________________________________________

## Datadog Integration

### Custom Metrics

```python
# packages/di-effect-observability/src/di_effect_observability/datadog.py
from datadog import statsd
from di_effect_core.injector.config import ResolutionMetrics

def record_resolution_datadog(metrics: ResolutionMetrics, service_name: str):
    """Record resolution metrics to Datadog."""
    # Timing metrics
    statsd.timing(
        'di_effect.resolution.duration',
        metrics.resolution_time_ms,
        tags=[f'service:{service_name}']
    )

    # Cache metrics
    statsd.increment(
        'di_effect.cache.hits',
        value=metrics.cache_hits,
        tags=['cache_type:singleton']
    )

    statsd.increment(
        'di_effect.cache.misses',
        value=metrics.cache_misses,
        tags=['cache_type:singleton']
    )

    # Graph size
    statsd.gauge(
        'di_effect.graph.size',
        metrics.graph_size
    )

    # Compilation
    if metrics.compilation_time_ms > 0:
        statsd.timing(
            'di_effect.compilation.duration',
            metrics.compilation_time_ms
        )
```

### Datadog Agent Config

```yaml
# datadog.yaml
dogstatsd_port: 8125
dogstatsd_non_local_traffic: true

logs_enabled: true
logs_config:
  container_collect_all: true
```

### Dashboard Example

```json
{
  "title": "DI Effect Performance",
  "widgets": [
    {
      "definition": {
        "title": "P99 Resolution Latency",
        "type": "timeseries",
        "requests": [
          {
            "q": "p99:di_effect.resolution.duration{*}",
            "display_type": "line"
          }
        ]
      }
    },
    {
      "definition": {
        "title": "Cache Hit Rate",
        "type": "query_value",
        "requests": [
          {
            "q": "sum:di_effect.cache.hits{*}.as_count() / (sum:di_effect.cache.hits{*}.as_count() + sum:di_effect.cache.misses{*}.as_count())",
            "aggregator": "avg"
          }
        ]
      }
    }
  ]
}
```

______________________________________________________________________

## CloudWatch Integration

### Boto3 Metrics

```python
# packages/di-effect-observability/src/di_effect_observability/cloudwatch.py
import boto3
from datetime import datetime
from di_effect_core.injector.config import ResolutionMetrics

cloudwatch = boto3.client('cloudwatch')

def record_resolution_cloudwatch(metrics: ResolutionMetrics, service_name: str):
    """Record resolution metrics to CloudWatch."""
    cloudwatch.put_metric_data(
        Namespace='DIEffect',
        MetricData=[
            {
                'MetricName': 'ResolutionDuration',
                'Value': metrics.resolution_time_ms,
                'Unit': 'Milliseconds',
                'Timestamp': datetime.utcnow(),
                'Dimensions': [
                    {'Name': 'ServiceName', 'Value': service_name}
                ]
            },
            {
                'MetricName': 'CacheHits',
                'Value': metrics.cache_hits,
                'Unit': 'Count',
                'Timestamp': datetime.utcnow()
            },
            {
                'MetricName': 'CacheMisses',
                'Value': metrics.cache_misses,
                'Unit': 'Count',
                'Timestamp': datetime.utcnow()
            }
        ]
    )
```

### CloudWatch Alarms

```yaml
# cloudformation template
Resources:
  HighLatencyAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: DIEffect-HighLatency
      MetricName: ResolutionDuration
      Namespace: DIEffect
      Statistic: Average
      Period: 300
      EvaluationPeriods: 2
      Threshold: 100  # 100ms
      ComparisonOperator: GreaterThanThreshold
      AlarmActions:
        - !Ref SNSTopic

  LowCacheHitRate:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: DIEffect-LowCacheHitRate
      Metrics:
        - Id: hit_rate
          Expression: "hits / (hits + misses)"
        - Id: hits
          MetricStat:
            Metric:
              Namespace: DIEffect
              MetricName: CacheHits
            Period: 300
            Stat: Sum
        - Id: misses
          MetricStat:
            Metric:
              Namespace: DIEffect
              MetricName: CacheMisses
            Period: 300
            Stat: Sum
      Threshold: 0.8  # 80%
      ComparisonOperator: LessThanThreshold
```

______________________________________________________________________

## Grafana Dashboards

### Prometheus Data Source

```json
{
  "dashboard": {
    "title": "DI Effect Performance",
    "panels": [
      {
        "title": "Resolution Latency",
        "targets": [
          {
            "expr": "histogram_quantile(0.50, rate(di_effect_resolution_duration_seconds_bucket[5m]))",
            "legendFormat": "P50"
          },
          {
            "expr": "histogram_quantile(0.95, rate(di_effect_resolution_duration_seconds_bucket[5m]))",
            "legendFormat": "P95"
          },
          {
            "expr": "histogram_quantile(0.99, rate(di_effect_resolution_duration_seconds_bucket[5m]))",
            "legendFormat": "P99"
          }
        ]
      },
      {
        "title": "Cache Performance",
        "targets": [
          {
            "expr": "sum(rate(di_effect_cache_hits_total[5m])) / (sum(rate(di_effect_cache_hits_total[5m])) + sum(rate(di_effect_cache_misses_total[5m])))",
            "legendFormat": "Hit Rate"
          }
        ]
      }
    ]
  }
}
```

______________________________________________________________________

## Alert Rules

### Latency Alerts

```yaml
# Prometheus alert rules
groups:
  - name: di_effect_performance
    interval: 30s
    rules:
    - alert: HighResolutionLatency
        expr: |
          histogram_quantile(0.99,
            rate(di_effect_resolution_duration_seconds_bucket[5m])
          ) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High DI resolution latency"
          description: "P99 latency is {{ $value }}s (threshold: 0.1s)"

    - alert: LowCacheHitRate
        expr: |
          sum(rate(di_effect_cache_hits_total[5m]))
            /
          (sum(rate(di_effect_cache_hits_total[5m]))
            + sum(rate(di_effect_cache_misses_total[5m])))
          < 0.8
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Low cache hit rate"
          description: "Cache hit rate is {{ $value | humanizePercentage }}"
```

______________________________________________________________________

## Best Practices

### 1. Metric Naming

- Use consistent prefixes: `di_effect.*`
- Include units in names: `_seconds`, `_bytes`
- Use tags/labels for dimensions

### 2. Sampling

For high-volume applications, sample metrics:

```python
import random

def should_record_metric() -> bool:
    return random.random() < 0.1  # 10% sampling

if should_record_metric():
    record_resolution(metrics, service_name, success)
```

### 3. Aggregation

Pre-aggregate metrics before export:

```python
aggregator = MetricsAggregator()

for _ in range(100):
    instance, metrics = injector.resolve_with_metrics(service)
    aggregator.record(metrics)

summary = aggregator.summary()
record_aggregated_metrics(summary)
```

### 4. Error Tracking

Always track errors separately:

```python
try:
    service = injector.resolve(MyService)
    record_resolution(metrics, "MyService", success=True)
except Exception as e:
    statsd.increment('di_effect.errors', tags=[f'error:{type(e).__name__}'])
    record_resolution(metrics, "MyService", success=False)
    raise
```

______________________________________________________________________

## See Also

- [Benchmark Guide](01_BENCHMARKS.md)
- [CI Integration](04_CI_INTEGRATION.md)
- [Troubleshooting](06_TROUBLESHOOTING.md)
