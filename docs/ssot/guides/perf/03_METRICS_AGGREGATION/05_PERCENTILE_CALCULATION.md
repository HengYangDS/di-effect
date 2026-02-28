# Percentile Calculation

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_METRICS_AGGREGATION.md](../03_METRICS_AGGREGATION.md)

Percentiles use linear interpolation between closest ranks:

```text
rank = (percentile / 100) * (n - 1)
value = lower + fraction * (upper - lower)
```

### Example

For values `[1.0, 2.0, 5.0, 10.0, 20.0]`:

- **P50 (median)**: rank = 0.50 * 4 = 2.0 -> `5.0`
- **P95**: rank = 0.95 * 4 = 3.8 -> `10.0 + 0.8 * (20.0 - 10.0)` = `18.0`
- **P99**: rank = 0.99 * 4 = 3.96 -> `10.0 + 0.96 * (20.0 - 10.0)` = `19.6`

---
