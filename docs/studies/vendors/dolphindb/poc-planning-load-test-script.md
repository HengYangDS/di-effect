---
Status: stable
Date: 2026-04-14
---

# Core Templates: Load Test Script

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-07.03 Load Test Script (Skeleton)

```text
// Write load test
row_count = ROW_COUNT // resolve from load test plan
symbols = SYMBOLS // symbol list for the test
price_max = PRICE_MAX
size_max = SIZE_MAX

data = table(
  row_count:0,
  `date`ts`sym`price`size,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT]
)
data[`ts] = now() + 1..row_count
data[`date] = date(data[`ts])
data[`sym] = take(symbols, row_count)
data[`price] = rand(price_max, row_count)
data[`size] = rand(size_max, row_count)
pt = loadTable("dfs://md_tick", "tick")
pt.append!(data)

// Query load test
window_ms = WINDOW_MS // resolve from policy.metric.window.fast and convert to ms
select avg(price) from pt where sym=PRIMARY_SYMBOL and ts >= now()-window_ms
```