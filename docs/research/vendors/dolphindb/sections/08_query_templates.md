# 08 Streaming Templates: Query Templates

## 8.7 Query Templates (High-Frequency Scenarios)

```text
// 1) Asof join: align trades with quotes
select * from aj(trade, quote, `ts)

// 2) Rolling window aggregation
select sym, moving(avg, price, 60) as mavg_60 from tick

// 3) Partition-pruned query
select * from bar where date>=2025.01.01 and date<=2025.01.31 and sym in `A`B`C
```
