# 08 Streaming and Quality Templates

## 8.1 Extended DDL Templates (Trades, Orders, Positions)

### Trade table (TSDB)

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

### Order flow table (TSDB)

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

### Position table (PKEY or OLAP)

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

## 8.4 Data Quality Validation Templates

```text
// Null checks
select count(*) as null_ts from tick where isNull(ts)

// Dedup checks
select sym, ts, count(*) as c from tick group by sym, ts having c > 1

// Key consistency
select sym from trade where sym not in (select sym from instrument)
```

### Quality checklist (template)

| Check | Description | Failure handling |
| --- | --- | --- |
| schema/version | field consistency and version match | block publish |
| row_count | row count drift in key tables | quarantine |
| null_ratio | null ratio in critical fields | alert or block |
| key_uniqueness | primary/composite key uniqueness | block publish |
| time_order | time series monotonicity | trigger replay |
| pit_gap | PIT gap check | freeze + backfill |

Notes:

- Gold datasets run strict mode; Silver/Bronze can degrade to alerts.
- Results should sync to data map health snapshots.

## 8.5 Extended DDL Templates (Cash, Corporate Actions, Risk, NAV, Signals)

### Cash ledger (PKEY/OLAP)

```text
// database: dfs://cash
// engine: PKEY (if frequent updates)
db = database("dfs://cash", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`account`currency`amount`type`ref_id`balance,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, SYMBOL, STRING, DOUBLE]
)

pt = db.createPartitionedTable(schema, "cash_ledger", `date`account)
```

### Corporate actions (OLAP)

```text
// database: dfs://corp_action
db = database("dfs://corp_action", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`sym`action_type`ratio`cash_div`ex_date`pay_date,
  [DATE, SYMBOL, SYMBOL, DOUBLE, DOUBLE, DATE, DATE]
)

pt = db.createPartitionedTable(schema, "corp_action", `date`sym)
```

### Risk metrics (OLAP)

```text
// database: dfs://risk
db = database("dfs://risk", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`portfolio`var`cvar`beta`delta`gamma`vega,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "risk_metrics", `date`portfolio)
```

### NAV and performance (OLAP)

```text
// database: dfs://nav
db = database("dfs://nav", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`portfolio`nav`pnl`ret`drawdown,
  [DATE, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "nav", `date`portfolio)
```

### Strategy signals (OLAP/TSDB)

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

## 8.6 End-to-End Streaming Pipeline (Skeleton)

```text
// 1) Shared stream tables
share streamTable(1:0, `ts`sym`price`size, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as tick_stream
bar_out = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

// 2) Create stream engine
engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=60000,
  step=60000,
  metrics=<avg(price) as avg_px>,
  dummyTable=tick_stream,
  outputTable=bar_out,
  timeColumn=`ts,
  keyColumn=`sym
)

// 3) Subscribe input stream -> engine
// subscribeTable(tableName=`tick_stream, actionName="bar_1m_sub", handler=engine, msgAsTable=true)

// 4) Persist output
// def persist_bar(t){ loadTable("dfs://md_bar", "bar").append!(t) }
// subscribeTable(tableName=`bar_out, actionName="bar_persist", handler=persist_bar, msgAsTable=true)
```

## 8.7 Query Templates (High-Frequency Scenarios)

```text
// 1) Asof join: align trades with quotes
select * from aj(trade, quote, `ts)

// 2) Rolling window aggregation
select sym, moving(avg, price, 60) as mavg_60 from tick

// 3) Partition-pruned query
select * from bar where date>=2025.01.01 and date<=2025.01.31 and sym in `A`B`C
```

## 8.8 Parameterized Load Test (Skeleton)

```text
def genTick(n, syms){
  t = table(n:0, `date`ts`sym`price`size, [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT])
  t[`ts] = now() + 1..n
  t[`date] = date(t[`ts])
  t[`sym] = take(syms, n)
  t[`price] = rand(10.0, n)
  t[`size] = rand(100, n)
  return t
}

// Parameters
n = 1000000
syms = `A`B`C`D`E`F`G`H`I`J
batch = 200000

pt = loadTable("dfs://md_tick", "tick")

for(i in 0..(n/batch-1)){
  pt.append!(genTick(batch, syms))
}
```
