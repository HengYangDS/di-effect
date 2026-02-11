# 08 Streaming Templates: Engines and SQL

## 8.2 Stream Engine Configuration Examples

### Time-Series Engine (window aggregation)

```text
dummy = table(1:0, `ts`sym`price, [TIMESTAMP, SYMBOL, DOUBLE])
output = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=60000,
  step=60000,
  metrics=<avg(price) as avg_px>,
  dummyTable=dummy,
  outputTable=output,
  timeColumn=`ts,
  keyColumn=`sym
)
```

### Cross-Sectional Engine (latest snapshot)

```text
dummy = table(1:0, `ts`sym`price, [TIMESTAMP, SYMBOL, DOUBLE])
output = streamTable(1:0, `ts`index_px, [TIMESTAMP, DOUBLE])

engine = createCrossSectionalEngine(
  name="index_calc",
  metrics=<avg(price) as index_px>,
  dummyTable=dummy,
  outputTable=output,
  keyColumn=`sym
)
```

### Asof Join Engine (trade to quote)

```text
left = streamTable(1:0, `sym`ts`price`qty, [SYMBOL, TIMESTAMP, DOUBLE, INT])
right = streamTable(1:0, `sym`ts`bid`ask, [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE])
output = streamTable(1:0, `sym`ts`price`bid`ask, [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE, DOUBLE])

engine = createAsofJoinEngine(
  name="trade_quote_aj",
  leftTable=left,
  rightTable=right,
  outputTable=output,
  metrics=<price,bid,ask>,
  matchingColumn=`sym,
  timeColumn=`ts
)
```

## 8.3 Streaming SQL and CEP Templates

### Streaming SQL

```text
share streamTable(1:0, `ts`sym`price`qty, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as trades

queryId = registerStreamingSQL(
  "trade_avg",
  "select sym, avg(price) as avg_px from trades group by sym"
)
```

### CEP (event patterns)

```text
share streamTable(1:0, `ts`etype`sym`price`qty, [TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, INT]) as events
// Configure CEP rules and engines per official CEP docs.
```
