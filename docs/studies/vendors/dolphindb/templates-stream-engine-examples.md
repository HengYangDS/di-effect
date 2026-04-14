---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: Engine Configuration

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.02 Stream Engine Configuration Examples

### DDB-08.02.01 Time-Series Engine (window aggregation)

```text
dummy = table(1:0, `ts`sym`price, [TIMESTAMP, SYMBOL, DOUBLE])
output = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

// WINDOW_MS resolves from policy.metric.window.fast and converts to ms
engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=WINDOW_MS,
  step=WINDOW_MS,
  metrics=<avg(price) as avg_px>,
  dummyTable=dummy,
  outputTable=output,
  timeColumn=`ts,
  keyColumn=`sym
)
```

### DDB-08.02.02 Cross-Sectional Engine (latest snapshot)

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

### DDB-08.02.03 Asof Join Engine (trade to quote)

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