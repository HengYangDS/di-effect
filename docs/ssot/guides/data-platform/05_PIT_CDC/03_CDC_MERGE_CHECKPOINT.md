# Data Platform - PIT and CDC - CDC Merge and Checkpointing

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)

---

## Contents

- [CDC Merge and Checkpointing](#cdc-merge-and-checkpointing)

---

## CDC Merge and Checkpointing

### Implementation Anchor (Minimal)

> **Goal**: Keep Stage 1 helpers grounded in SSOT code paths.

Key takeaways:

- CDC normalization/merge/checkpoint/watermark helpers live in `di_effect_data.cdc`.
- Local checkpoint stores live in `di_effect_data.checkpoints` (file-based); adapter stores
  (Redis/PostgreSQL/etc.) are runtime-owned.

Minimal usage (Python):

```python
from di_effect_data.cdc import build_checkpoint
from di_effect_data.cdc import build_watermark
from di_effect_data.cdc import apply_cdc_events
from di_effect_data.cdc import normalize_cdc_events
from di_effect_data.checkpoints import FileCheckpointStore

events = normalize_cdc_events(raw_events)
zipper_rows = apply_cdc_events(existing_zipper_rows, events)
checkpoint = build_checkpoint(events, table="orders")
watermark = build_watermark(events, job="ods_zipper", table_name="orders")

store = FileCheckpointStore("checkpoints")
store.save("orders:cdc", checkpoint)
```

Notes:

- Use file stores only for PoC/local runs.
- Production checkpoint/watermark storage is adapter-owned (e.g., Redis/PostgreSQL).
- Redis store types include Redis-protocol engines (for example, Dragonfly); keep
  `checkpoint.store.type` as `redis` for portability.
- If you need a local resolver, inject factories into `resolve_checkpoint_store` and keep
  `checkpoint.store.uri` in metadata.
- For bootstraps, set `existing_zipper_rows = []` and the first batch will create version 1 rows.

### Zipper Merge Rules - CDC

Ordering:

- Sort events per `pk` by `(source_ts, source_seq)` where `source_seq` is binlog file+pos or CDC
  offset.
- Define a platform constant `FAR_FUTURE_TS` within DolphinDB's supported timestamp range.
- If multiple events share the same `source_ts`, the largest `source_seq` wins for that timestamp.
- If CDC lacks `source_seq`, derive a deterministic tie-breaker (e.g., `(ingest_ts, event_id)`), not
  arrival order.

1. If no current row exists, insert with `valid_from_ts = source_ts`, `valid_to_ts = FAR_FUTURE_TS`,
   `is_current = true`.
1. If current row exists and payload changes:

- close current row: `valid_to_ts = source_ts`, `is_current = false`
- insert new version with `valid_from_ts = source_ts`, `valid_to_ts = FAR_FUTURE_TS`,
  `is_current = true`

1. For deletes:

- close current row: `valid_to_ts = source_ts`, `is_current = false`
- insert tombstone with `op` = `d`, `valid_from_ts = source_ts`, `valid_to_ts = FAR_FUTURE_TS`,
  `is_current = true`

### CDC Merge Skeleton - DolphinDB

```text
// Minimal runnable merge; tune for batch/perf in production.
zipper = loadTable("dfs://ods", "ods_zipper")
events = select * from loadTable("dfs://ods", "raw_cdc_events")
 where table_name = `orders and ingest_ts between start_ts : end_ts
events = sort!(events, `pk`source_ts`source_seq)

// Choose a far-future timestamp within your DolphinDB range.
FAR_FUTURE_TS = 2099.12.31T23:59:59.999

pks = distinct events.pk
for (pkVal in pks) {
  ev = events[pk = pkVal]
  cur = select top 1 * from zipper where pk = pkVal and is_current = true order by version desc
  cur_exists = rows(cur) > 0
  cur_payload = ""
  cur_version = 0
  if (cur_exists) {
    cur_payload = cur.payload[0]
    cur_version = cur.version[0]
  }

  for (i in 0 : rows(ev) - 1) {
    op = ev.op[i]
    src_ts = ev.source_ts[i]
    src_seq = ev.source_seq[i]
    ingest_ts = ev.ingest_ts[i]
    payload = ev.payload[i]
    payload_hash = ev.hash[i]

    if (!cur_exists) {
      row = table(
        pkVal as pk,
        payload as payload,
        payload_hash as hash,
        src_ts as valid_from_ts,
        FAR_FUTURE_TS as valid_to_ts,
        true as is_current,
        1 as version,
        op as op,
        src_ts as source_ts,
        src_seq as source_seq,
        ingest_ts as ingest_ts
      )
      tableInsert(zipper, row)
      cur_exists = true
      cur_payload = payload
      cur_version = 1
      continue
    }

    if (op == `d) {
      update zipper set valid_to_ts = src_ts, is_current = false where pk = pkVal and is_current = true
      row = table(
        pkVal as pk,
        "" as payload,
        payload_hash as hash,
        src_ts as valid_from_ts,
        FAR_FUTURE_TS as valid_to_ts,
        true as is_current,
        cur_version + 1 as version,
        `d as op,
        src_ts as source_ts,
        src_seq as source_seq,
        ingest_ts as ingest_ts
      )
      tableInsert(zipper, row)
      cur_payload = ""
      cur_version = cur_version + 1
      continue
    }

    if (cur_payload == payload) { continue }

    update zipper set valid_to_ts = src_ts, is_current = false where pk = pkVal and is_current = true
    row = table(
      pkVal as pk,
      payload as payload,
      src_ts as valid_from_ts,
      FAR_FUTURE_TS as valid_to_ts,
      true as is_current,
      cur_version + 1 as version,
      `u as op,
      src_ts as source_ts,
      src_seq as source_seq,
      ingest_ts as ingest_ts
    )
    tableInsert(zipper, row)
    cur_payload = payload
    cur_version = cur_version + 1
  }
}
```

Notes:

- Dedup events by (`pk`, `source_ts`, `source_seq`) before merge to make retries idempotent.
- For production, batch by `pk` and use grouped updates to avoid row-by-row overhead.
- Keep `op` and payload conventions aligned with your CDC source.
- If the source allows primary key changes, normalize them into `delete` + `create` in the ingest
  adapter.

### CDC Checkpoint - Minimal

```text
// A tiny checkpoint table to resume CDC safely.
db_meta = database("dfs://meta", HASH, [STRING, 16])
chk_schema = table(
 1:0,
 `job`table_name`last_ingest_ts`last_source_ts`last_source_seq`updated_at,
 [STRING, STRING, TIMESTAMP, TIMESTAMP, LONG, TIMESTAMP]
)
db_meta.createPartitionedTable(chk_schema, `cdc_checkpoint, `job)

chk = loadTable("dfs://meta", "cdc_checkpoint")
last = select top 1 * from chk
 where job = "ods_zipper" and table_name = "orders"
 order by updated_at desc
if (rows(last) == 0) {
 start_ts = 1970.01.01T00:00:00.000
 start_seq = 0
} else {
 start_ts = last.last_ingest_ts[0]
 start_seq = last.last_source_seq[0]
}
```

Checkpoint write (after a successful batch):

```text
insert into chk values("ods_zipper", "orders", end_ingest_ts, end_source_ts, end_source_seq, now())
```

Notes:

- `last_source_seq` stores the normalized ordering key (from binlog/LSN).
- Keep `table_name` as STRING in meta tables; cast SYMBOL names at write time.

### Advanced CDC Scenarios (Appendix)

Moved to [Data Platform - PIT and CDC - CDC Merge and Checkpointing Appendix](09_CDC_MERGE_CHECKPOINT_APPENDIX.md) for:

- Stream/table checkpoint consistency and idempotency patterns.
- Retry/replay, watermark, rollback, and repair runbooks.
- Production merge templates and validation checklists.
