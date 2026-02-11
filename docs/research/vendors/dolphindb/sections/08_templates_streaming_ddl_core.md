# 08 Streaming Templates: Core DDL

## 8.1 Core DDL Templates (Trades, Orders, Positions)

### 8.1.1 Trade table (TSDB)

```text
// database: dfs://trade
db = database("dfs://trade", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`trade_id`price`qty`side`venue,
  [DATE, TIMESTAMP, SYMBOL, LONG, DOUBLE, LONG, SYMBOL, SYMBOL]
)

pt = db.createPartitionedTable(schema, "trade", `date`sym)
```

### 8.1.2 Order flow table (TSDB)

```text
// database: dfs://order
db = database("dfs://order", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`order_id`price`qty`side`status`action,
  [DATE, TIMESTAMP, SYMBOL, LONG, DOUBLE, LONG, SYMBOL, SYMBOL, SYMBOL]
)

pt = db.createPartitionedTable(schema, "order", `date`sym)
```

### 8.1.3 Position table (PKEY or OLAP)

```text
// database: dfs://position
// engine: PKEY (if frequent updates)
db = database("dfs://position", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`account`sym`qty`avg_cost`pnl,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, LONG, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "position", `date`account)
```
