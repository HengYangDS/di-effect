# Data Platform - PIT and CDC - Query and Failure Handling

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Contents

- [PIT Query and Serving](#pit-query-and-serving)
- [CDC Failure Handling and Controls](#cdc-failure-handling-and-controls)

______________________________________________________________________

## PIT Query and Serving

### PIT Query Pattern

```text
zipper = loadTable("dfs://ods", "ods_zipper")
asOfTs = 2025.01.01T00:00:00.000
pkVal = "ABC123"
select * from zipper
where pk = pkVal
 and asOfTs >= valid_from_ts
 and asOfTs < valid_to_ts
 and op != `d
```

Notes:

- `is_current` marks the latest version for a `pk`, which may be a tombstone.
- Use `op` != `d` for live rows and drop the filter for audit views.

For bitemporal inspection:

```text
zipper = loadTable("dfs://ods", "ods_zipper")
asOfTs = 2025.01.01T00:00:00.000
asOfIngestTs = 2025.01.02T00:00:00.000
pkVal = "ABC123"
select * from zipper
where pk = pkVal
 and asOfTs >= valid_from_ts
 and asOfTs < valid_to_ts
 and ingest_ts <= asOfIngestTs
 and op != `d
```

### PIT Join Strategy - Multi-Table

Use one of the following patterns to keep PIT joins consistent:

1. **As-of join** (simplest)

```text
asOfTs = 2025.01.01T00:00:00.000
fact = loadTable("dfs://ods", "ods_fact")
dim = loadTable("dfs://ods", "ods_dim")
select f.*, d.*
from fact f, dim d
where f.dim_id = d.pk
 and f.as_of_ts = asOfTs
 and f.as_of_ts >= d.valid_from_ts
 and f.as_of_ts < d.valid_to_ts
 and d.op != `d
```

2. **PIT keyset table** (stable, scalable)

```text
pit_schema = table(1:0, `as_of_ts`dim_id`dim_version, [TIMESTAMP, STRING, INT])
db.createPartitionedTable(pit_schema, `pit_keys, `dim_id)
```

Build `pit_keys` per batch; join facts to the precomputed dimension version for that `as_of_ts`.

Notes:

- Use the same `as_of_ts` for all joins in a query.
- Prefer PIT keysets when joining many dimensions.
- Treat PIT keysets as derived artifacts with lineage.
- If you use a composite database, partition `pit_keys` by `dim_id` + `as_of_ts`.

______________________________________________________________________

## CDC Failure Handling and Controls

### Recovery Runbook - CDC Down

| Step     | Trigger                | Action                               | Output          |
| -------- | ---------------------- | ------------------------------------ | --------------- |
| Detect   | `data.cdc.lag_s` > SLA | raise alert, freeze compaction       | gap window      |
| Decide   | binlog retained?       | yes -> resume; no -> snapshot repair | recovery plan   |
| Repair   | binlog truncated       | take consistent snapshot + diff      | repaired zipper |
| Validate | drift check            | checksum snapshot vs zipper          | pass/fail       |
| Resume   | CDC healthy            | restart from latest checkpoint       | steady state    |

Notes:

- Store last good binlog pos in `checkpoint.*`.
- Record gap windows in audit logs with `release.version`.
- Keep repair runs idempotent and backfillable.

### CDC Failure Handling - Robust

Key takeaways:

- Prefer checkpoint resume when binlogs are intact.
- Snapshot repair is a controlled exception with explicit gap marking.
- Always validate zipper invariants before re-opening traffic.

Case A: **binlog retained**

- Resume CDC from last checkpoint (`checkpoint.*`).
- No gap; no repair required.

Case B: **binlog truncated**

- Take a consistent snapshot with binlog position (record in `snapshot_store.binlog_pos`).
- Diff snapshot vs current zipper state.
- Apply snapshot repair:
  - new rows -> insert version at `snapshot_ts`
  - changed rows -> close + insert
  - missing rows -> close current + insert tombstone with `op` = `d`

**Continued**:

- Reset CDC checkpoint to the snapshot position and resume from the next offset.
- Mark a **gap interval** in audit/observability for transparency.

Recovery checklist (compact):

1. Detect: confirm `data.cdc.lag_s` breach and missing binlog window.
1. Freeze: pause compaction, hold promotion gates, open incident.
1. Snapshot: take consistent snapshot and record `snapshot_store.binlog_pos`.
1. Repair: apply snapshot repair (diff -> close + insert -> tombstone).
1. Validate: run zipper checks + checksum vs snapshot.
1. Resume: reset checkpoint, restart CDC from next offset.
1. Monitor: confirm `pit.gap.count=0` and `quality.pass=true`.

Notes:

- During freeze, block downstream publish for affected partitions.
- Record `gap_start_ts`, `gap_end_ts`, and `release.version` in audit logs.
- Keep `snapshot_ts` aligned to the snapshot anchor used for the diff and repair.
- Set `audit.degraded=true` for the gap window until `gap.resolved`.

### Operational Controls

| State    | Signal                   | Action            | Recovery       |
| -------- | ------------------------ | ----------------- | -------------- |
| Healthy  | `data.cdc.lag_s` \<= SLA | normal            | n/a            |
| Lagging  | `data.cdc.lag_s` > SLA   | alert + throttle  | restart CDC    |
| Degraded | `pit.gap.count` > 0      | snapshot repair   | mark gap       |
| Down     | no events                | failover snapshot | rebuild zipper |

Notes:

- Treat "no events" as no offset advancement for > 2x expected interval.
- If `data.cdc.lag_s` is rising and offsets are static, escalate to Down.

Operational ownership matrix (minimal):

| Signal                    | Severity | Owner          | Immediate action                   | Gate  |
| ------------------------- | -------- | -------------- | ---------------------------------- | ----- |
| `data.cdc.lag_s` > SLA    | P2       | Platform/SRE   | restart CDC, widen replay          | warn  |
| `pit.gap.count` > 0       | P1       | SRE + Data Eng | freeze compaction, snapshot repair | block |
| `pit.overlap.count` > 0   | P1       | Data Eng       | repair zipper window               | block |
| `pit.coverage_pct` < 0.95 | P1       | Platform       | backfill + quarantine window       | block |
| `audit.degraded=true`     | P1       | Platform       | block promotion, fix audit sink    | block |

Notes:

- Route alerts by `ownership.team` and `catalog.owner`.
- Use `release.version` to correlate incidents and recovery runs.

### Gap Registry and Invariants

Key takeaways:

- Gaps are first-class metadata, not silent failures.
- Zipper tables must satisfy strict temporal invariants.

#### CDC/Watermark/Gap Glossary (PIT)

Key takeaways:

- CDC, watermark, and gaps are separate concepts; do not conflate.
- Watermark advances only after merge + validation succeed.
- Gap registry is the system of record for missing history.

| Term              | Meaning                      | Source               | Used for             |
| ----------------- | ---------------------------- | -------------------- | -------------------- |
| CDC               | change stream from source    | binlog/LSN/connector | zipper updates       |
| Watermark         | safe event-time boundary     | merge pipeline       | late-event handling  |
| Late event        | event earlier than watermark | CDC payload          | replay buffer        |
| Gap               | missing event interval       | CDC health           | repair workflow      |
| Snapshot          | consistent source image      | snapshot job         | bootstrap/repair     |
| Checkpoint        | last processed offset        | meta store           | resume CDC           |
| Snapshot position | CDC offset at snapshot       | source metadata      | deterministic repair |
| PIT view          | as-of query result           | zipper table         | reporting            |

#### Checkpoint/Watermark/Backfill/Gaps - Field Map

Key takeaways:

- Checkpoint and watermark advance only after successful merge + validation.
- Backfill windows must align with gap windows and late buffers.
- Gap registry is the authoritative source of missing intervals.

| Concept     | Key/Field                          | Store              | Purpose                     | Notes                  |
| ----------- | ---------------------------------- | ------------------ | --------------------------- | ---------------------- |
| Checkpoint  | `checkpoint.key`                   | metadata           | identifies checkpoint scope | pipeline or step       |
| Checkpoint  | `last_source_ts`/`last_source_seq` | `cdc_checkpoint`   | resume CDC                  | align to snapshot      |
| Watermark   | `event_time`                       | `cdc_watermark`    | safe event-time boundary    | advance after validate |
| Backfill    | `backfill.event_window`            | metadata           | replay window               | bounded reprocess      |
| Gap         | `gap_start_ts`/`gap_end_ts`        | `cdc_gap_registry` | missing interval            | audit + repair         |
| Gap status  | `resolved_at`                      | `cdc_gap_registry` | open/closed                 | null => open           |
| Late buffer | `late.max_age`                     | metrics            | late-event pressure         | triggers replay        |
| Audit       | `audit.degraded`                   | metrics            | platform risk               | blocks promotion       |

Gap registry (minimal):

| Field          | Meaning                       | Notes                               |
| -------------- | ----------------------------- | ----------------------------------- |
| `gap_id`       | unique gap id                 | `{job}:{table_name}:{gap_start_ts}` |
| `table_name`   | source table                  | aligns with CDC table               |
| `gap_start_ts` | first missing event time      | from CDC lag window                 |
| `gap_end_ts`   | last missing event time       | snapshot anchor                     |
| `reason`       | `cdc_down`/`binlog_truncated` | root cause                          |
| `resolved_by`  | `resume`/`snapshot_repair`    | remediation                         |
| `created_at`   | record time                   | ingestion timestamp                 |
| `resolved_at`  | closure time                  | null until resolved                 |

#### Gap Registry Table (DolphinDB)

```text
db_meta = database("dfs://meta", HASH, [STRING, 16])
gap_schema = table(
 1:0,
 `gap_id`table_name`gap_start_ts`gap_end_ts`reason`resolved_by`created_at`resolved_at,
 [STRING, STRING, TIMESTAMP, TIMESTAMP, SYMBOL, SYMBOL, TIMESTAMP, TIMESTAMP]
)
db_meta.createPartitionedTable(gap_schema, `cdc_gap_registry, `table_name)
```

Notes:

- `gap_id` can be `{job}:{table_name}:{gap_start_ts}` for deterministic identity.
- If `table_name` is stored as SYMBOL elsewhere, cast to string here or use a SYMBOL-hash meta database.
- Emit `pit.gap.count` from the registry; treat any value > 0 as active gaps.
- Treat `resolved_at = NULL` as the canonical open-gap indicator.

Zipper invariants:

- No overlapping `(valid_from_ts, valid_to_ts)` for the same `pk`.
- Exactly one `is_current=true` row per `pk` (tombstone allowed).
- `valid_to_ts` >= `valid_from_ts` for all rows (zero-length is valid when timestamps collide).
- `version` is monotonic per `pk`.
- Ordering uses `(source_ts, source_seq)` to break ties.

See "Zipper Validation - Minimal" for executable DolphinDB checks.

Invariant -> Signal mapping (minimal):

| Invariant         | Check                     | Signal              | Gate  |
| ----------------- | ------------------------- | ------------------- | ----- |
| No overlaps       | `overlap` empty           | `pit.overlap.count` | block |
| Single current    | `dup_current` empty       | `pit.current.count` | block |
| Range valid       | `bad_interval` empty      | `pit.range.count`   | block |
| Version monotonic | `version_backwards` empty | `pit.version.count` | block |

### Automation Hooks - Optional

Key takeaways:

- Auto-detect lag and trigger repair.
- Keep repairs idempotent and observable.
- Preserve audit trails for all remediation.

Suggested hooks:

- `data.cdc.lag_s` breach -> open incident + pause compaction.
- `pit.gap.count` > 0 -> snapshot repair job with `backfill.*` window.
- `gap.resolved` -> resume CDC from latest checkpoint.

Recommended checks:

- CDC lag SLI (`data.cdc.lag_s`)
- snapshot vs zipper checksum drift
- gap registry + audit events

Notes:

- Store CDC checkpoints in `checkpoint.*` (external store).
- Use `backfill.*` windows to manage repair runs.
- Keep PIT logic in adapters/ODS pipelines, not core.
