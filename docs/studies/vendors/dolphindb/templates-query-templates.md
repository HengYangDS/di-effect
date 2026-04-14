---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: Query Templates

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.09 Query Templates (High-Frequency Scenarios)

```text
// Asof join: align trades with quotes
select * from aj(trade, quote, `ts)

// Rolling window aggregation
select sym, moving(avg, price, WINDOW_N) as mavg_window from tick

// Partition-pruned query
select * from bar where date >= start_date and date <= end_date and sym in SYMBOLS
```