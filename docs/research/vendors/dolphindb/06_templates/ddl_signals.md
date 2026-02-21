# 08 Streaming Templates: DDL (Signals)

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-08.07 Strategy Signals

Placeholders: `PARTITION_START_DATE`, `PARTITION_END_DATE`, `HASH_BUCKETS`.
Resolve placeholders using partition policy and sizing guidance per DDB-07.01 in `docs/research/vendors/dolphindb/sections/07_templates_ddl.md` DDL templates.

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
