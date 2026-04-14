---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: DDL (Cash and Corporate Actions)

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.05 Cash Ledger and Corporate Actions

Placeholders: `PARTITION_START_DATE`, `PARTITION_END_DATE`, `HASH_BUCKETS`. Resolve placeholders
using partition policy and sizing guidance per DDB-07.01 in
[poc-planning-templates-ddl.md](poc-planning-templates-ddl.md) DDL templates.

### DDB-08.05.01 Cash ledger (PKEY/OLAP)

```text
// database: dfs://cash
// engine: PKEY (if frequent updates)
db = database("dfs://cash", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`ts`account`currency`amount`type`ref_id`balance,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, SYMBOL, STRING, DOUBLE]
)

pt = db.createPartitionedTable(schema, "cash_ledger", `date`account)
```

### DDB-08.05.02 Corporate actions (OLAP)

```text
// database: dfs://corp_action
db = database("dfs://corp_action", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`sym`action_type`ratio`cash_div`ex_date`pay_date,
  [DATE, SYMBOL, SYMBOL, DOUBLE, DOUBLE, DATE, DATE]
)

pt = db.createPartitionedTable(schema, "corp_action", `date`sym)
```