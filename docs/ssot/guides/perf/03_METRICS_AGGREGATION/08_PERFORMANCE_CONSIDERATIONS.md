# Performance Considerations

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_METRICS_AGGREGATION.md](../03_METRICS_AGGREGATION.md)

### Memory Usage

Each `ResolutionMetrics` consumes ~100 bytes. For 1,000 metrics:

```python
aggregator = MetricsAggregator()
# Memory: ~100KB for 1,000 metrics
```

**Recommendation**: Reset aggregator periodically (e.g., every minute) to bound memory.

### Computation Cost

`summary()` computation is O(n log n) due to sorting for percentiles:

- 100 metrics: ~0.1ms
- 1,000 metrics: ~1ms
- 10,000 metrics: ~10ms

**Recommendation**: Call `summary()` infrequently (e.g., once per time window).

---
