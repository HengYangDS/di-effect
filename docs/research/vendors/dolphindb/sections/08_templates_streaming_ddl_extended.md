# 08 Streaming Templates: Extended DDL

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
