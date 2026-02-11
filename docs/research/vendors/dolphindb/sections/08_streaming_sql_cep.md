# 08 Streaming Templates: Streaming SQL and CEP

## 8.3 Streaming SQL and CEP Templates

### 8.3.1 Streaming SQL

```text
share streamTable(1:0, `ts`sym`price`qty, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as trades

queryId = registerStreamingSQL(
  "trade_avg",
  "select sym, avg(price) as avg_px from trades group by sym"
)
```

### 8.3.2 CEP (event patterns)

```text
share streamTable(1:0, `ts`etype`sym`price`qty, [TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, INT]) as events
// Configure CEP rules and engines per official CEP docs.
```
