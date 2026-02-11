# 08 Streaming Templates: DDL (Signals)

## 8.7 Strategy Signals

### 8.7.1 Strategy signals (OLAP/TSDB)

```text
// database: dfs://signal
db = database("dfs://signal", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`signal`value`confidence`horizon,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, DOUBLE, INT]
)

pt = db.createPartitionedTable(schema, "signal", `date`sym)
```
