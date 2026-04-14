---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: DDL (Risk and NAV)

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.06 Risk Metrics and NAV

Placeholders: `PARTITION_START_DATE`, `PARTITION_END_DATE`, `HASH_BUCKETS`. Resolve placeholders
using partition policy and sizing guidance per DDB-07.01 in
[poc-planning-templates-ddl.md](poc-planning-templates-ddl.md) DDL templates.

### DDB-08.06.01 Risk metrics (OLAP)

```text
// database: dfs://risk
db = database("dfs://risk", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`ts`portfolio`var`cvar`beta`delta`gamma`vega,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "risk_metrics", `date`portfolio)
```

### DDB-08.06.02 NAV and performance (OLAP)

```text
// database: dfs://nav
db = database("dfs://nav", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`portfolio`nav`pnl`ret`drawdown,
  [DATE, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "nav", `date`portfolio)
```