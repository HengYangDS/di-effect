# 08 Streaming Templates: Query Templates

## 8.9 Query Templates (High-Frequency Scenarios)

```text
// 1) Asof join: align trades with quotes
select * from aj(trade, quote, `ts)

// 2) Rolling window aggregation
select sym, moving(avg, price, WINDOW_N) as mavg_window from tick

// 3) Partition-pruned query
select * from bar where date >= start_date and date <= end_date and sym in SYMBOLS
```
