---
Status: stable
Date: 2026-04-14
---

# Core Templates: DDL

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-07.01 DDL Template Conventions

- Note: `date` is the partition column; set `date = date(ts)` before write.
- Note: choose engine per workload (OLAP/TSDB/PKEY/IMOLTP/VectorDB/TextDB).
- Placeholders: `PARTITION_START_DATE`, `PARTITION_END_DATE`, `HASH_BUCKETS`.
- Resolve partition ranges from data coverage and retention; size `HASH_BUCKETS` from volume and
  query concurrency.

### DDB-07.01.01 Tick table (TSDB)

```text
// database: dfs://md_tick
// partition: VALUE(date) + HASH(sym)
db = database("dfs://md_tick", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`ts`sym`price`size`side`exch`seq,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT, SYMBOL, SYMBOL, LONG]
)

pt = db.createPartitionedTable(schema, "tick", `date`sym)
```

### DDB-07.01.02 Bar table (TSDB/OLAP)

```text
// database: dfs://md_bar
db = database("dfs://md_bar", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`ts`sym`open`high`low`close`volume`vwap,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE]
)

pt = db.createPartitionedTable(schema, "bar", `date`sym)
```

### DDB-07.01.03 Order book snapshot (TSDB)

```text
// database: dfs://md_book
db = database("dfs://md_book", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`ts`sym`bid_px`bid_sz`ask_px`ask_sz,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE[], INT[], DOUBLE[], INT[]]
)

pt = db.createPartitionedTable(schema, "book", `date`sym)
```

### DDB-07.01.04 Dimension table (PKEY/OLAP)

```text
// database: dfs://ref
// engine: PKEY (if frequent updates)
db = database("dfs://ref", HASH, [HASH_BUCKETS])

schema = table(
  1:0,
  `sym`exch`asset_class`tick_size`multiplier,
  [SYMBOL, SYMBOL, SYMBOL, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "instrument", `sym)
```

### DDB-07.01.05 Factor table (OLAP)

```text
// database: dfs://factor
db = database("dfs://factor", COMPO, [VALUE, HASH], [date(PARTITION_START_DATE)..date(PARTITION_END_DATE), HASH_BUCKETS])

schema = table(
  1:0,
  `date`ts`sym`factor_1`factor_2`meta,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, STRING]
)

pt = db.createPartitionedTable(schema, "factor", `date`sym)
```