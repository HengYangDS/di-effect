# 08 Streaming Templates: Streaming SQL and CEP

- **Last Updated**: 2026-02-20

______________________________________________________________________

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
