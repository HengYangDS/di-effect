# Data Platform - PIT and CDC - CDC Merge and Checkpointing

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Contents

- [CDC Merge and Checkpointing](#cdc-merge-and-checkpointing)

---

## CDC Merge and Checkpointing

### Implementation Anchor (Minimal)

> **Goal**: Keep Stage 1 helpers grounded in SSOT code paths.

Key takeaways:

- CDC normalization/merge/checkpoint/watermark helpers live in `di_effect_data.cdc`.
- Local checkpoint stores live in `di_effect_data.checkpoints` (file-based); adapter stores (Redis/PostgreSQL/etc.) are runtime-owned.

Minimal usage (Python):

```python
from di_effect_data.cdc import build_checkpoint
from di_effect_data.cdc import build_watermark
from di_effect_data.cdc import apply_cdc_events
from di_effect_data.cdc import normalize_cdc_events
from di_effect_data.checkpoints import FileCheckpointStore

events = normalize_cdc_events(raw_events)
zipper_rows = apply_cdc_events(existing_zipper_rows, events)
checkpoint = build_checkpoint(events, table='orders')
watermark = build_watermark(events, job='ods_zipper', table_name='orders')

store = FileCheckpointStore('checkpoints')
store.save('orders:cdc', checkpoint)
```

Notes:

- Use file stores only for PoC/local runs.
- Production checkpoint/watermark storage is adapter-owned (e.g., Redis/PostgreSQL).
- Redis store types include Redis-protocol engines (for example, Dragonfly);
  keep `checkpoint.store.type` as `redis` for portability.
- If you need a local resolver, inject factories into `resolve_checkpoint_store` and keep `checkpoint.store.uri` in metadata.
- For bootstraps, set `existing_zipper_rows = []` and the first batch will create version 1 rows.

### Zipper Merge Rules - CDC

Ordering:

- Sort events per `pk` by `(source_ts, source_seq)` where `source_seq` is binlog file+pos or CDC offset.
- Define a platform constant `FAR_FUTURE_TS` within DolphinDB's supported timestamp range.
- If multiple events share the same `source_ts`, the largest `source_seq` wins for that timestamp.
- If CDC lacks `source_seq`, derive a deterministic tie-breaker (e.g., `(ingest_ts, event_id)`), not arrival order.

1) If no current row exists, insert with `valid_from_ts = source_ts`, `valid_to_ts = FAR_FUTURE_TS`, `is_current = true`.
2) If current row exists and payload changes:
 - close current row: `valid_to_ts = source_ts`, `is_current = false`
 - insert new version with `valid_from_ts = source_ts`, `valid_to_ts = FAR_FUTURE_TS`, `is_current = true`
3) For deletes:
 - close current row: `valid_to_ts = source_ts`, `is_current = false`
 - insert tombstone with `op` = `d`, `valid_from_ts = source_ts`, `valid_to_ts = FAR_FUTURE_TS`, `is_current = true`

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
    payload = ev.after[i]

    if (!cur_exists) {
      row = table(
        pkVal as pk,
        payload as payload,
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
- If the source allows primary key changes, normalize them into `delete` + `create` in the ingest adapter.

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

### Stream vs Table Checkpoint Consistency

Use two checkpoint levels:

- **Stream checkpoint**: global binlog/LSN cursor used to resume ingestion.
- **Table checkpoint**: per-table cursor used to validate PIT merges and gap repair.

Consistency rules:

- Stream checkpoint must be **>=** every table checkpoint (same ordering key).
- In a single batch fan-out, stream checkpoint should **equal** the max table checkpoint.
- If stream < any table, treat as inconsistent: roll back the table checkpoint or re-run merge.
- If table merges lag, do **not** advance stream checkpoint beyond the last fully merged event.

### CDC Idempotency - Event Log

```text
// Event log for idempotent retries.
event_log_schema = table(1:0, `event_id`table_name`ingest_ts, [STRING, STRING, TIMESTAMP])
db_meta.createPartitionedTable(event_log_schema, `cdc_event_log, `event_id)

event_log = loadTable("dfs://meta", "cdc_event_log")
events = select * from events where event_id not in (select event_id from event_log)
```

After merge:

```text
insert into event_log select event_id, string(table_name) as table_name, ingest_ts from events
```

Notes:

- Retain event log longer than your max retry window.
- If `event_id` is missing, use a composite key (`pk`, `source_ts`, `source_seq`) for dedup.
- Parallelize only across disjoint `pk` ranges to avoid write conflicts.
- Store `table_name` as STRING in meta tables to keep a single STRING-hash meta DB; normalize SYMBOL names at write time.

### CDC Merge - Batch + Parallel Safety

```text
// Partition work by pk_bucket assigned at CDC ingest time.
worker_id = 0
worker_count = 8
batch_size = 1000

events = select * from loadTable("dfs://ods", "raw_cdc_events")
 where table_name = `orders
 and ingest_ts between start_ts : end_ts
 and pk_bucket = worker_id
events = sort!(events, `pk`source_ts`source_seq)
pks = distinct events.pk

for (i in 0:ceil(rows(pks) / batch_size)-1) {
 batch_pks = pks[i * batch_size : (i + 1) * batch_size - 1]
 ev = events[pk in batch_pks]
 // Reuse the CDC merge loop for each pk in ev.
}
```

Notes:

- `pk_bucket` should be computed upstream (e.g., `pk_hash % worker_count`) to avoid non-deterministic sharding.
- Workers must not overlap `pk_bucket` ranges; this guarantees no write conflicts.
- Use the same `worker_count` for both CDC ingest and zipper merge workers.

### CDC Merge Template - Production

```text
zipper = loadTable("dfs://ods", "ods_zipper")
events = select * from loadTable("dfs://ods", "raw_cdc_events")
 where table_name = `orders
 and ingest_ts between start_ts : end_ts
 and pk_bucket = worker_id
// Assume events are deduped by event_log or upstream CDC.
events = sort!(events, `pk`source_ts`source_seq)
FAR_FUTURE_TS = 2099.12.31T23:59:59.999

pks = distinct events.pk
for (i in 0:ceil(rows(pks) / batch_size)-1) {
 batch_pks = pks[i * batch_size : (i + 1) * batch_size - 1]
 ev = events[pk in batch_pks]
 if (rows(ev) == 0) { continue }

 ins = table(
 1:0,
 `pk`payload`valid_from_ts`valid_to_ts`is_current`version`op`source_ts`source_seq`ingest_ts,
 [STRING, STRING, TIMESTAMP, TIMESTAMP, BOOL, INT, SYMBOL, TIMESTAMP, LONG, TIMESTAMP]
 )

 for (pkVal in distinct ev.pk) {
 per = ev[pk = pkVal]
 cur = select top 1 * from zipper where pk = pkVal and is_current = true order by version desc
 cur_exists = rows(cur) > 0
 cur_payload = iif(cur_exists, cur.payload[0], "")
 cur_version = iif(cur_exists, cur.version[0], 0)

 if (cur_exists) {
 update zipper set valid_to_ts = per.source_ts[0], is_current = false where pk = pkVal and is_current = true
 }

 n = rows(per)
 next_ts = per.source_ts[1:]
 next_ts = append!(next_ts, FAR_FUTURE_TS)

 for (j in 0:n-1) {
 op = per.op[j]
 payload = per.after[j]
 if (op != `d and payload == cur_payload) { continue }
 cur_version = cur_version + 1
 row_payload = payload
 if (op == `d) { row_payload = "" }
 insert into ins values(pkVal, row_payload, per.source_ts[j], next_ts[j], j == n - 1, cur_version, op, per.source_ts[j], per.source_seq[j], per.ingest_ts[j])
 cur_payload = row_payload
 }
 }

 tableInsert(zipper, ins)
}
```

Notes:

- This reduces zipper updates to one close per `pk` and bulk inserts for new versions.
- Prefer `tableInsert` for partitioned tables to avoid local append overhead.
- If you need strict bitemporal correctness, prefer `(source_ts, source_seq)` ordering and dedup first.

### Retry/Replay Runbook - Compact

| Scenario      | Window                   | Action           | Safeguard            | Retention                   |
| ------------- | ------------------------ | ---------------- | -------------------- | --------------------------- |
| CDC retry     | last checkpoint -> now   | replay events    | dedup by `event_id`  | event log >= retry window   |
| CDC gap       | gap_start -> snapshot_ts | snapshot repair  | gap registry         | keep gap >= audit SLA       |
| Late arrivals | `backfill.event_window`  | reprocess window | idempotent sink      | keep checkpoints >= window  |
| Rebuild       | full history             | rebuild zipper   | checksum vs snapshot | keep snapshots >= retention |

Notes:

- Checkpoints are authoritative for resume; snapshots are authoritative for repair.
- Keep event log, checkpoints, and gap registry aligned to the same retention policy.

### Zipper Validation - Minimal

```text
zipper = loadTable("dfs://ods", "ods_zipper")
t = select pk, valid_from_ts, valid_to_ts, is_current, version, op from zipper
t = sort!(t, `pk`valid_from_ts)

dup_current = select pk, count(*) as cnt from t where is_current = true group by pk having cnt <> 1
bad_interval = select * from t where valid_to_ts < valid_from_ts
overlap = select * from t context by pk having valid_from_ts < prev(valid_to_ts)
version_backwards = select * from t context by pk having version < prev(version)

// Inspect non-empty result sets to locate violations.
```

### CDC Watermark and Late Buffer - Minimal Schema

> **Goal**: Define the meta tables used by streaming merge and replay.

Key takeaways:

- Keep meta tables in a STRING-hash meta database.
- Store `table_name` as STRING for cross-system consistency.
- Cast SYMBOL fields when writing from raw CDC events.

```text
db_meta = database("dfs://meta", HASH, [STRING, 16])

watermark_schema = table(
 1:0,
 `job`table_name`event_time`updated_at,
 [STRING, STRING, TIMESTAMP, TIMESTAMP]
)
db_meta.createPartitionedTable(watermark_schema, `cdc_watermark, `job)

late_schema = table(
 1:0,
 `event_id`table_name`pk`op`before`after`source_ts`source_seq`ingest_ts,
 [STRING, STRING, STRING, STRING, STRING, STRING, TIMESTAMP, LONG, TIMESTAMP]
)
db_meta.createPartitionedTable(late_schema, `cdc_late_buffer, `table_name)
```

Notes:

- Cast SYMBOL fields (`table_name`, `op`) to STRING on insert (see streaming merge snippet).
- Keep meta table retention aligned with backfill SLA.

### Streaming Merge - Watermark + Late Arrivals

```text
// Use watermark to define "safe" event time, keep late events in a side buffer.
// Schema: (`job`, `table_name`, `event_time`, `updated_at`), store `table_name` as STRING in meta tables.
watermark = loadTable("dfs://meta", "cdc_watermark")
wm = select top 1 * from watermark where job = "ods_zipper" and table_name = "orders" order by updated_at desc
if (rows(wm) == 0) {
 wm_ts = 1970.01.01T00:00:00.000
} else {
 wm_ts = wm.event_time[0]
}

late_threshold_s = 300
late_cutoff = wm_ts - late_threshold_s * 1000

events = select * from loadTable("dfs://ods", "raw_cdc_events")
 where table_name = `orders and ingest_ts between start_ts : end_ts

on_time = select * from events where source_ts >= late_cutoff
late = select
 event_id,
 string(table_name) as table_name,
 pk,
 string(op) as op,
 before,
 after,
 source_ts,
 source_seq,
 ingest_ts
 from events where source_ts < late_cutoff

// Process on-time events into zipper.
// Store late events for a separate replay pipeline.
late_buf = loadTable("dfs://meta", "cdc_late_buffer")
append!(late_buf, late)
```

Notes:

- Watermark should advance only after successful zipper merge.
- Late events can be replayed in a bounded backfill window.
- Keep late buffer retention aligned with backfill SLA.

### Watermark Commit - Atomic-ish

```text
// Commit pattern: merge -> validate -> update watermark.
end_event_ts = max(on_time.source_ts)  // from the just-merged batch window
merge_ok = true
if (merge_ok) {
 // Lightweight validation: current rows per pk and monotonic version.
 violations = select count(*) from zipper context by pk having sum(iif(is_current, 1, 0)) <> 1 or version < prev(version)
 if (rows(violations) == 0) {
 insert into watermark values("ods_zipper", "orders", end_event_ts, now())
 }
}
```

Notes:

- If validation fails, do not advance watermark; open incident and run repair.
- For strict atomicity, store watermark in the same transactional system as zipper updates.

### Watermark + Checkpoint Consistency Matrix

| Scenario      | Watermark      | Checkpoint                | Action           | Rationale                |
| ------------- | -------------- | ------------------------- | ---------------- | ------------------------ |
| Merge success | advance        | advance                   | commit both      | safe to progress         |
| Merge fail    | do not advance | do not advance            | retry            | keep event window intact |
| Partial batch | do not advance | do not advance            | rerun batch      | avoid gaps               |
| Replay window | hold           | roll back to window start | reprocess        | deterministic replay     |
| Late repair   | hold           | keep                      | repair pk window | watermark unchanged      |

Notes:

- Always advance watermark after checkpoint; never the reverse.
- If checkpoint is ahead of watermark, rewind checkpoint to watermark.

### Checkpoint Rollback + Replay - Minimal

```text
chk = loadTable("dfs://meta", "cdc_checkpoint")
wm = loadTable("dfs://meta", "cdc_watermark")

last_wm = select top 1 * from wm where job = "ods_zipper" and table_name = "orders" order by updated_at desc
if (rows(last_wm) == 0) {
 // No watermark recorded; skip rollback.
} else {
 wm_ts = last_wm.event_time[0]
 update chk set last_ingest_ts = wm_ts, last_source_ts = wm_ts, last_source_seq = 0
  where job = "ods_zipper" and table_name = "orders"
}

// Replay from wm_ts by re-running CDC merge for [wm_ts, now()].
```

Notes:

- Use this only after validating that watermark is correct and stable.
- Keep replay windows bounded to avoid full reprocess.

### Late Buffer Audit + Cleanup

```text
late_buf = loadTable("dfs://meta", "cdc_late_buffer")
cutoff = now() - 7 * 24 * 3600 * 1000

// Audit counts
late_stats = select count(*) as cnt, min(source_ts) as min_ts, max(source_ts) as max_ts from late_buf

// Cleanup: keep only last 7 days (or SLA window)
delete from late_buf where ingest_ts < cutoff
```

Notes:

- Keep late buffer retention >= backfill window.
- If late buffer grows, increase replay frequency or widen watermark lag.

### Late Buffer Trigger - Policy

| Signal             | Condition        | Action              | Guardrail        |
| ------------------ | ---------------- | ------------------- | ---------------- |
| `late.count`       | > 1e6            | trigger replay      | cap per-run      |
| `late.max_age`     | > 24h            | trigger replay      | alert on failure |
| `late.growth_rate` | rising 3 windows | widen watermark lag | preserve SLA     |

Notes:

- Use the smallest replay window that fixes the observed drift.
- Prefer replay off-peak to reduce zipper contention.

### Snapshot Repair - Dry-Run Diff

```text
// Diff snapshot vs zipper without applying changes.
snap = loadTable("dfs://ods", "snapshot_store")
zipper = loadTable("dfs://ods", "ods_zipper")

snap_ts = 2025.01.01T00:00:00.000
snap_rows = select pk, payload from snap where snapshot_ts = snap_ts
cur_rows = select pk, payload from zipper where is_current = true and op != `d

new_rows = select * from snap_rows where pk not in (select pk from cur_rows)
missing_rows = select * from cur_rows where pk not in (select pk from snap_rows)
changed_rows = select * from snap_rows as s, cur_rows as c where s.pk = c.pk and s.payload != c.payload
```

Notes:

- Use these result sets to estimate repair impact before mutating zipper.
- For large tables, hash payloads and compare hashes to reduce memory.

### Late Event Repair - Targeted

```text
// For a late event, re-open and rebuild only the affected pk range.
late = select * from loadTable("dfs://meta", "cdc_late_buffer") where table_name = "orders"
late = sort!(late, `pk`source_ts`source_seq)

zipper = loadTable("dfs://ods", "ods_zipper")
pks = distinct late.pk

for (pkVal in pks) {
 // Extract zipper rows overlapping late window.
 min_ts = min(late[pk = pkVal].source_ts)
 max_ts = max(late[pk = pkVal].source_ts)
 window = select * from zipper where pk = pkVal and valid_from_ts <= max_ts and valid_to_ts >= min_ts

 // Rebuild by removing window rows and re-applying ordered events for pk.
 delete from zipper where pk = pkVal and valid_from_ts <= max_ts and valid_to_ts >= min_ts
 // Re-run merge for pkVal using window + late events ordered by (source_ts, source_seq).
}
```

Notes:

- Bound the window to `min_ts..max_ts` to avoid full rewrites.
- If deletes are present, ensure tombstones are rebuilt correctly.
