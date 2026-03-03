# Data Platform - PIT and CDC - Foundations

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)

---

## Contents

- [Point-in-Time (PIT) in ODS](#point-in-time-pit-in-ods)
- [PIT/CDC Meta Tables - SSOT (Minimal)](#pitcdc-meta-tables---ssot-minimal)

---

## Point-in-Time (PIT) in ODS

> **Goal**: Preserve point-in-time history even when source rows are overwritten.

Key takeaways:

- Use dual ingestion: CDC for fidelity and snapshots for recovery.
- Build a bitemporal zipper table in ODS with total ordering.
- Use half-open intervals `[valid_from, valid_to)` to avoid epsilon bugs.
- Detect gaps early and repair deterministically with explicit tombstones.

### Pipeline Layout - Dual Channel

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Src["Source"]
 direction LR
 S["MySQL"]
 end
 subgraph Ingest["Ingest"]
 direction LR
 C["CDC"]
 Snap["Snapshot"]
 end
 subgraph Stage["Staging"]
 direction LR
 Raw["Raw Log"]
 Store["Snapshot Store"]
 end
 subgraph Ods["ODS"]
 direction LR
 Z["ODS Zipper"]
 PIT["PIT View"]
 end

 S --> C
 S --> Snap
 C --> Raw
 Snap --> Store
 Raw --> Z
 Store --> Z
Z --> PIT

classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
class S layer3
class C,Snap,Raw,Store layer2
class Z,PIT layer1
```

### Temporal Fields - PIT

Key takeaways:

- Keep event time, ingest time, and effective time separate.
- Use `(source_ts, source_seq)` as the total order for merges.
- Queries use `as_of_ts` against `[valid_from_ts, valid_to_ts)`.

| Field           | Meaning           | Source            | Used for         |
| --------------- | ----------------- | ----------------- | ---------------- |
| `source_ts`     | event/commit time | CDC payload       | merge ordering   |
| `source_seq`    | tie-breaker       | binlog/LSN/offset | stable ordering  |
| `ingest_ts`     | arrival time      | ingestion service | audit + debug    |
| `snapshot_ts`   | snapshot anchor   | snapshot job      | bootstrap/repair |
| `valid_from_ts` | effective start   | merge             | PIT queries      |
| `valid_to_ts`   | effective end     | merge             | PIT queries      |
| `as_of_ts`      | query time        | caller            | PIT lookup       |
| `version`       | monotonic counter | merge             | invariants       |
| `is_current`    | current flag      | merge             | fast lookup      |

Notes:

- If `source_seq` is missing, derive a deterministic tie-breaker (e.g., `(ingest_ts, event_id)`).
- `ingest_ts` should never be used as the primary ordering key.
- Represent open-ended rows with `valid_to_ts = FAR_FUTURE_TS` (avoid NULLs).
- Normalize binlog/LSN offsets into a monotonic `source_seq` for ordering; keep the raw offset in
  `snapshot_store.binlog_pos` if needed.

### CDC Op Mapping - Common

| CDC op | Meaning       | Zipper action                    |
| ------ | ------------- | -------------------------------- |
| `c`    | create/insert | insert new version               |
| `u`    | update        | close current + insert new       |
| `d`    | delete        | close current + insert tombstone |
| `r`    | snapshot read | treat as `c` at `snapshot_ts`    |

Notes:

- Normalize CDC ops at ingest so merge logic stays simple.
- For deletes, set `payload` to `NULL`/empty; keep audit images in a separate metadata stream.

### DolphinDB Tables - Minimal

```text
// ODS database (partition by pk; adjust bucket count as needed)
db = database("dfs://ods", HASH, [STRING, 16])

raw_schema = table(
 1:0,
 `event_id`table_name`pk`op`payload`hash`source_ts`source_seq`ingest_ts,
 [STRING, SYMBOL, STRING, SYMBOL, STRING, STRING, TIMESTAMP, LONG, TIMESTAMP]
)
db.createPartitionedTable(raw_schema, `raw_cdc_events, `pk)

snap_schema = table(
 1:0,
 `snapshot_id`snapshot_ts`table_name`pk`payload`binlog_pos,
 [STRING, TIMESTAMP, SYMBOL, STRING, STRING, STRING]
)
db.createPartitionedTable(snap_schema, `snapshot_store, `pk)

zipper_schema = table(
 1:0,
 `pk`payload`hash`valid_from_ts`valid_to_ts`is_current`version`op`source_ts`source_seq`ingest_ts,
 [STRING, STRING, STRING, TIMESTAMP, TIMESTAMP, BOOL, INT, SYMBOL, TIMESTAMP, LONG, TIMESTAMP]
)
db.createPartitionedTable(zipper_schema, `ods_zipper, `pk)
```

Notes:

- For non-partitioned tables, use `db.createTable` (or `saveTable`) instead of
  `createPartitionedTable`.
- If you need time-based pruning, use a composite database (hash by `pk` + range by time). Ensure
  each table partitions on its time column (`source_ts`, `snapshot_ts`, `valid_from_ts`,
  `as_of_ts`).
- Capture a snapshot position (`binlog_pos`/`lsn`) so snapshot repair can resume CDC
  deterministically.
- Store DB-specific positions in `snapshot_store.binlog_pos` (MySQL binlog, PostgreSQL LSN, SQL
  Server LSN).
- The minimal schema hashes all tables by `pk`; for production, follow the recommended partitioning
  section below.

### PIT/CDC Meta Tables - SSOT (Minimal)

> **Goal**: Keep PIT/CDC meta tables consistent across docs and systems.

Key takeaways:

- All meta tables live in `dfs://meta` and use a STRING-hash database.
- Store `table_name` as STRING; cast from SYMBOL when writing from raw CDC.
- Schema details are defined in the PIT/CDC chapters (linked below).

| Table              | Purpose             | Partition key | Notes                                                                                                                   |
| ------------------ | ------------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `cdc_checkpoint`   | resume CDC          | `job`         | see [Data Platform - PIT and CDC - CDC Merge and Checkpointing](03_CDC_MERGE_CHECKPOINT.md#cdc-checkpoint---minimal)    |
| `cdc_event_log`    | idempotency         | `event_id`    | see [Data Platform - PIT and CDC - CDC Merge and Checkpointing](03_CDC_MERGE_CHECKPOINT.md#cdc-merge-and-checkpointing) |
| `cdc_watermark`    | event-time boundary | `job`         | see [Data Platform - PIT and CDC - CDC Merge and Checkpointing](03_CDC_MERGE_CHECKPOINT.md#cdc-merge-and-checkpointing) |
| `cdc_late_buffer`  | late-event buffer   | `table_name`  | see [Data Platform - PIT and CDC - CDC Merge and Checkpointing](03_CDC_MERGE_CHECKPOINT.md#cdc-merge-and-checkpointing) |
| `cdc_gap_registry` | missing intervals   | `table_name`  | see [Data Platform - PIT and CDC - Query and Failure Handling](04_PIT_QUERY_FAILURES.md#gap-registry-table-dolphindb)   |

Notes:

- Keep meta table retention aligned with `backfill.event_window` and incident SLA.
- Use the same `table_name` string across checkpoint, watermark, and gap registry.

### Bootstrap (First Load)

Key takeaways:

- Seed ODS from a consistent snapshot and record the exact snapshot position.
- Initialize the CDC checkpoint from the snapshot position to avoid overlap gaps.
- Start CDC from the next position after snapshot to preserve ordering.

Minimal bootstrap steps:

1. Take a consistent snapshot; store rows in `snapshot_store` with `snapshot_ts` and `binlog_pos`.
1. Insert snapshot rows into `ods_zipper` with `op` set to `c` (create),
   `valid_from_ts = snapshot_ts`, and `valid_to_ts = FAR_FUTURE_TS`.
1. Set `cdc_checkpoint` to the snapshot position and start CDC from the next offset.

Notes:

- If the source cannot provide a precise LSN/binlog position, define a snapshot window and record a
  gap interval.
- Always validate zipper invariants after the bootstrap load.
- For checkpoints, align `last_source_ts`/`last_source_seq` with the snapshot position to avoid
  replays.

### Partition and Storage Strategy - Recommended

> **Goal**: Keep PIT queries fast and retention manageable.

Key takeaways:

- Hash by `pk` for merge locality; add time range for pruning.
- Keep CDC raw and zipper tables in separate partitions to avoid hotspotting.
- Retention is policy-driven; compact only after PIT gaps are resolved.

| Table            | Partition key                     | Query pattern               | Notes                            |
| ---------------- | --------------------------------- | --------------------------- | -------------------------------- |
| `raw_cdc_events` | hash `pk` + range `source_ts`     | merge by pk, replay by time | compute `pk_bucket` for parallel |
| `snapshot_store` | range `snapshot_ts`               | latest snapshot by time     | keep last N snapshots            |
| `ods_zipper`     | hash `pk` + range `valid_from_ts` | PIT by pk + as-of           | keep `valid_to_ts` for joins     |

Notes:

- If composite databases are not available, start with hash on `pk` and rely on retention + ingest
  window scans.
- Keep partition counts moderate to avoid small-file overhead.

### Capacity, Retention, and Backfill Planning

> **Goal**: Balance storage cost, PIT accuracy, and recovery speed.

Key takeaways:

- Size by event volume and average versions per `pk`, not only row count.
- Retention and backfill windows are policy-controlled; avoid ad hoc overrides.
- Archive only after gaps are resolved and PIT checks pass.

Sizing formula (estimate):

```text
daily_events = qps * 86400
daily_bytes = daily_events * avg_event_bytes
zipper_bytes ~= daily_bytes * avg_versions_per_pk
retention_bytes ~= zipper_bytes * retention_days
```

| Layer            | Primary driver    | Retention    | Backfill window         | Notes                       |
| ---------------- | ----------------- | ------------ | ----------------------- | --------------------------- |
| `raw_cdc_events` | ingest volume     | short        | full gap window         | keep long enough for replay |
| `snapshot_store` | snapshot size     | medium       | snapshot interval       | keep last N snapshots       |
| `ods_zipper`     | versions per `pk` | long         | `backfill.event_window` | PIT source of truth         |
| `pit_keys`       | dimensional joins | short/medium | batch window            | rebuildable artifact        |

Notes:

- Keep `raw_cdc_events` retention >= max replay window + incident SLA.
- Align `backfill.event_window` with late-arrival distribution and watermark lag.
- Archive `ods_zipper` partitions only after PIT validation passes.

### Lifecycle and Compaction Flow - PIT

> **Goal**: Make PIT lifecycle explicit and operable.

Key takeaways:

- Always validate before compaction or archive.
- Gap repair is a loop; resume only after validation passes.
- Archive only stable partitions to keep PIT correct.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Ingest["Ingest"]
 direction LR
 A["CDC Ingest"]
 B["Zipper Merge"]
 end
 subgraph Validate["Validate"]
 direction LR
 C["PIT Validate"]
 D{Gap Detected}
 end
 subgraph Repair["Repair"]
 direction LR
 E["Snapshot Repair"]
 end
 subgraph Lifecycle["Lifecycle"]
 direction LR
 F["Compact Purge"]
 G["Archive Partitions"]
 end
 subgraph Serve["Serve"]
 direction LR
 H["Serve PIT"]
 end

 A --> B --> C --> D
 D -->|Yes| E --> C
 D -->|No| F --> G --> H

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,C,E,F,G,H step
 class D decision
```

Notes:

- Compaction should not run while `pit.gap.count` > 0.
- Archive only partitions older than the maximum backfill window.

### Capacity Heuristics - Rules of Thumb

| Workload      | Signal                | Rule of thumb                       | Action              |
| ------------- | --------------------- | ----------------------------------- | ------------------- |
| High churn    | versions per `pk` > 5 | increase `raw_cdc_events` retention | widen replay window |
| Late arrivals | `late.max_age` rising | widen watermark lag by 2x           | increase backfill   |
| PIT latency   | as-of query slow      | add time range partition            | tune index + cache  |
| Merge lag     | zipper lag > SLA      | raise `resource.concurrency`        | add workers         |

### Compaction and Archive Strategy - Template

> **Goal**: Provide a safe, repeatable PIT compaction and archive workflow.

Key takeaways:

- Compaction is a maintenance pipeline with explicit gates.
- Archive and delete are separate steps with approval hooks.
- All actions are auditable and reversible within a window.

Workflow (staged):

1. Freeze: pause compaction if `pit.gap.count` > 0 or `audit.degraded`.
1. Validate: run PIT invariants and checksum vs last snapshot.
1. Compact: merge small partitions, rewrite with same keys.
1. Verify: re-run invariants on compacted partitions.
1. Archive: move cold partitions to object storage.
1. Delete: remove archived partitions after TTL.

Policy keys:

- `lifecycle.retention_days`: minimum hot retention.
- `lifecycle.archive_uri`: archive destination.
- `maintenance.window`: allowed maintenance window.
- `checkpoint.freeze`: compaction freeze signal.

Minimal compaction job (pseudocode):

```text
cutoff_hot = now() - retention_days * 86400 * 1000
cutoff_archive = now() - (retention_days + archive_grace_days) * 86400 * 1000

if (pit_gap_count > 0 or audit_degraded) {
 // Skip this run when gaps or degraded audit are active.
} else {
 parts = listPartitions("dfs://ods", "ods_zipper")
 hot = parts[partition_end_ts < cutoff_hot and partition_end_ts >= cutoff_archive]

 for (p in hot) {
  compactPartition("dfs://ods", "ods_zipper", p)
  validatePartition("dfs://ods", "ods_zipper", p)
  archivePartition(p, archive_uri)
 }
}
```

Notes:

- Keep an archive grace period for rollback.
- Never delete before archive success is confirmed.
- Run compaction off-peak and cap per-run partitions.

### Operational Dashboard - PIT Metrics

> **Goal**: Provide a minimal, actionable PIT dashboard.

Key takeaways:

- Alerts map to concrete remediation steps.
- Keep a single source of truth for thresholds.
- Use environment-specific overrides for dev/test.

| Metric               | Threshold                 | Severity     | Action                       |
| -------------------- | ------------------------- | ------------ | ---------------------------- |
| `data.cdc.lag_s`     | > SLA                     | warn -> page | restart CDC, widen replay    |
| `pit.gap.count`      | > 0                       | page         | pause compaction, run repair |
| `zipper.merge.lag_s` | > SLA                     | warn         | add workers, tune batch      |
| `pit.query.p95_ms`   | > target                  | warn         | add range partitions         |
| `audit.degraded`     | > 0 in prod               | page         | block promotion              |
| `late.max_age`       | > `backfill.event_window` | warn         | replay late buffer           |

Notes:

- Thresholds should be defined in metadata (`obs.*`, `sla.*`) and referenced here.
- Alerts should include `release.version` and `ownership.team` for routing.

### Policy to Action Map - PIT

> **Goal**: Tie policy keys to runtime actions and metrics in one place.

Key takeaways:

- Every policy key maps to a concrete action and a measurable signal.
- Actions remain adapter-owned, but keys are stable.

| Policy key                 | Runtime action        | Primary metric            | Notes                    |
| -------------------------- | --------------------- | ------------------------- | ------------------------ |
| `backfill.event_window`    | replay late buffer    | `late.max_age`            | widen only with approval |
| `checkpoint.freeze`        | pause compaction      | `pit.gap.count`           | freeze on gap            |
| `lifecycle.retention_days` | select hot partitions | `zipper.partition.count`  | retention gate           |
| `lifecycle.archive_uri`    | archive partitions    | `archive.job.count`       | immutable storage        |
| `obs.freshness_sla_s`      | SLA alert             | `data.cdc.lag_s`          | scheduler and CDC        |
| `resource.concurrency`     | scale workers         | `zipper.merge.lag_s`      | avoid oversub            |
| `quality.profile`          | validate PIT          | `quality.pass`            | fail fast in prod        |
| `sla.max_duration_s`       | timeout runs          | `pipeline.run.duration_s` | per env override         |

Notes:

- Policy keys live in the policy registry (`di_effect_data/pkgdata/policy/registry.toml`) (SSOT); Policy
  DSL - Metadata Keys is the documentation mirror (see
  [Policy DSL - Metadata Keys](../90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md)); metrics are
  emitted by adapters and hooks.
- Prefer adapter defaults only when metadata is missing.
