---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: DDL (Signals)

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.07 Strategy Signals

Placeholders: `PARTITION_START_DATE`, `PARTITION_END_DATE`, `HASH_BUCKETS`. Resolve placeholders
using partition policy and sizing guidance per DDB-07.01 in
[poc-planning-templates-ddl.md](poc-planning-templates-ddl.md) DDL templates.

### DDB-08.07.01 Strategy signals (OLAP/TSDB)

```text
// database: dfs://signal
db = database("dfs://signal", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`ts`sym`signal`value`confidence`horizon,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, DOUBLE, INT]
)

pt = db.createPartitionedTable(schema, "signal", `date`sym)
```