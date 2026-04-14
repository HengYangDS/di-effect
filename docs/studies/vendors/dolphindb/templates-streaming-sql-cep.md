---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: Streaming SQL and CEP

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.03 Streaming SQL and CEP Templates

### DDB-08.03.01 Streaming SQL

```text
share streamTable(1:0, `ts`sym`price`qty, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as trades

queryId = registerStreamingSQL(
  "trade_avg",
  "select sym, avg(price) as avg_px from trades group by sym"
)
```

### DDB-08.03.02 CEP (event patterns)

```text
share streamTable(1:0, `ts`etype`sym`price`qty, [TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, INT]) as events
// Configure CEP rules and engines per official CEP docs.
```