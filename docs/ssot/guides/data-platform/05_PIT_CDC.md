# Pit Cdc

Status: Active
Last Updated: 2026-03-23


## Data Platform - PIT and CDC - Foundations

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Point-in-Time (PIT) in ODS](#point-in-time-pit-in-ods)
- [PIT/CDC Meta Tables - SSOT (Minimal)](#pitcdc-meta-tables---ssot-minimal)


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
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

## Data Platform - PIT and CDC - Operations and Recovery

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [PIT Operations and Risk Management](#pit-operations-and-risk-management)
- [PIT Recovery Workflow](#pit-recovery-workflow)


## PIT Operations and Risk Management

### Rollback Window and Archive Restore

> **Goal**: Provide a safe rollback path for PIT changes.

Key takeaways:

- Rollback is bounded and auditable.
- Restores use archived partitions and replay windows.
- Always re-validate PIT invariants after restore.

Rollback window:

- Define `rollback.window_days` in policy or env config.
- Keep archive grace >= rollback window.

Restore flow (compact):

1. Identify drifted partitions (checksum or PIT validation).
1. Restore archived partitions to a staging area.
1. Swap partitions atomically (or by controlled detach/attach).
1. Re-run PIT validation and emit audit event.

Minimal restore checklist:

- Record `release.version` and the script registry hash (`script.hash`) for the restore run.
- Re-run `pit.gap.count` checks and `quality.pass`.
- Keep old partitions for N hours before delete.

### PIT Incident Runbook - Compact

> **Goal**: Provide a minimal, executable runbook for PIT incidents.

Key takeaways:

- Always preserve evidence before repair.
- Repairs must be idempotent and auditable.
- Validate, then reopen traffic.

| Step | Trigger             | Action                             | Output          |
| ---- | ------------------- | ---------------------------------- | --------------- |
| 1    | `pit.gap.count` > 0 | freeze compaction + capture window | incident record |
| 2    | checksum drift      | snapshot diff + identify pk range  | repair plan     |
| 3    | CDC down            | resume or snapshot repair          | zipper patched  |
| 4    | validation fail     | restore partitions + replay        | PIT restored    |
| 5    | recovery            | unfreeze + monitor                 | normal          |

Notes:

- Always log `release.version`, `run_id`, and `ownership.team`.
- Use `backfill.event_window` for bounded replays.

### PIT Failure Modes - Cause -> Fix

| Symptom                | Likely cause               | Fix                      | Prevent              |
| ---------------------- | -------------------------- | ------------------------ | -------------------- |
| PIT gaps               | CDC lag or truncation      | snapshot repair + replay | retain binlog longer |
| Duplicate versions     | replay without dedup       | event log + idempotency  | enforce dedup        |
| Slow PIT queries       | no time partitions         | add range partition      | cache PIT keys       |
| Merge backlog          | low concurrency            | raise workers            | auto-scale by lag    |
| Drift after compaction | compaction before validate | restore + revalidate     | enforce gate         |

### Incident Ownership and Escalation

> **Goal**: Clarify who owns which step during PIT incidents.

Key takeaways:

- Each step has a single owner and a fallback owner.
- Escalation is time-bound and logged.

| Step                | Primary owner | Backup owner | SLA     |
| ------------------- | ------------- | ------------ | ------- |
| Detect + freeze     | SRE           | Platform     | 15 min  |
| CDC restore         | Platform      | Data Eng     | 1 hour  |
| Snapshot repair     | Data Eng      | Platform     | 4 hours |
| Validation + reopen | SRE           | Platform     | 1 hour  |

Notes:

- Ownership is tied to `ownership.team`.
- Escalations are logged as audit events.

### Maintenance Window and Risk Scoring

> **Goal**: Make PIT changes predictable and low risk.

Key takeaways:

- Run risky changes only in maintenance windows.
- Risk score gates approvals.

Risk score (0-10):

- +3 if affected partitions > 30% of hot set
- +2 if `pit.gap.count` > 0 in last 24h
- +2 if rollback window < 3 days
- +1 if CDC lag > SLA in last 6h
- +2 if compaction touches `is_current` rows

Rules:

- Score \<= 3: auto-approve in maintenance window.
- Score 4-6: manual approval required.
- Score >= 7: block; require incident review.

Maintenance window:

- Default: 01:00-05:00 local time.
- Override only with change ticket.

### Escalation Ladder - L1-L3

> **Goal**: Provide a simple escalation path for PIT incidents.

Key takeaways:

- Each level has a clear ownership boundary.
- Escalation is time-boxed.

| Level | Owner       | Scope                          | Escalate if                  |
| ----- | ----------- | ------------------------------ | ---------------------------- |
| L1    | SRE on-call | detect/freeze/notify           | no recovery plan in 30 min   |
| L2    | Platform    | CDC restore + replay           | repair not stable in 2 hours |
| L3    | Data Eng    | snapshot repair + schema drift | data correctness risk        |

Notes:

- Record escalation in audit logs with `ownership.team`.
- Always attach incident id and affected `release.version`.

### Change Risk Checklist - PIT

> **Goal**: Gate risky PIT changes with a lightweight checklist.

Checklist (pass/fail):

- Backfill window aligned with `backfill.event_window`.
- Archive grace >= rollback window.
- `pit.gap.count` is 0 for 24h.
- PIT validation clean on last run.
- CDC lag within `obs.freshness_sla_s`.
- Approver recorded with `principal` and change ticket.

### Orchestrator Recovery Mapping - PIT

> **Goal**: Map PIT recovery actions to each orchestrator.

Key takeaways:

- Recovery steps remain consistent; only the API surface differs.
- Keep `run_id`, `release.version`, and `backfill.*` consistent across systems.

| Orchestrator     | Freeze compaction                   | Replay window                        | Restore run                   |
| ---------------- | ----------------------------------- | ------------------------------------ | ----------------------------- |
| Airflow          | pause DAG / set `max_active_runs=0` | trigger backfill DAG with `--conf`   | manual run with `dagrun.conf` |
| Dagster          | stop schedules / disable sensor     | `RunRequest` with `backfill.*` tags  | re-run job with tags          |
| Prefect          | pause deployment                    | `client.create_flow_run` with params | rerun deployment              |
| DolphinScheduler | pause workflow                      | start instance with `startParams`    | new instance with params      |

Notes:

- Use the same `backfill.window` and `backfill.event_window` across systems.
- Always tag runs with `release.version` and `ownership.team`.


## PIT Recovery Workflow

### Recovery Parameter Template - PIT

> **Goal**: Standardize recovery parameters across orchestrators.

Key takeaways:

- Parameter names are stable across schedulers.
- Defaults are explicit and overridable per env.

| Key                     | Type | Required | Notes                                            |
| ----------------------- | ---- | -------- | ------------------------------------------------ |
| `backfill.window`       | str  | yes      | ISO range (for example, `2024-01-01/2024-01-07`) |
| `backfill.event_window` | str  | yes      | ISO duration (for example, `PT6H`)               |
| `backfill.max_runs`     | int  | no       | cap for replay batches                           |
| `backfill.dedup_key`    | str  | no       | defaults to `event_id`                           |
| `partition.key`         | str  | no       | for targeted replays                             |
| `partition.value`       | str  | no       | partition value                                  |
| `checkpoint.freeze`     | bool | no       | pause compaction                                 |
| `checkpoint.reset`      | bool | no       | reset checkpoint to window start                 |

Notes:

- Pass these via `dagrun.conf`, tags, or parameters depending on orchestrator.
- Always include `release.version` and `ownership.team` in run tags.

### Cross-System Recovery Consistency - Rules

> **Goal**: Prevent semantic drift across DAG/Job/Flow recovery.

Key takeaways:

- Recovery semantics are identical; only transport differs.
- Avoid hidden retries that reapply side effects.

Rules:

- Replay window must match `backfill.window` exactly across systems.
- `backfill.event_window` is the only source of late-event coverage.
- `checkpoint.reset=true` is allowed only in maintenance window.
- `partition.key/value` must map to the same partition selection.
- Recovery runs must be tagged with `release.version` and the script registry hash (`script.hash`).
- Retry policy for recovery is stricter (lower retry count).

### Recovery Consistency Test Checklist

> **Goal**: Validate adapter recovery semantics across orchestrators.

Checklist:

- Same `backfill.window` produces identical `run_id` or equivalent tags across orchestrators.
- `checkpoint.reset=true` is blocked outside maintenance window.
- `partition.key/value` filters the same dataset slice.
- Recovery retries are lower than normal retries.
- `release.version` + script registry hash (`script.hash`) present on recovery runs.
- `pit.gap.count` > 0 triggers compaction freeze consistently.

### Lineage Gap Replay Consistency - Validation Flow

> **Goal**: Ensure lineage and data map stay consistent after PIT replay.

Key takeaways:

- Validate lineage edges and data map snapshots after replay.
- Align recovery evidence with impact analysis reports.
- Store validation artifacts in the audit sink.

Validation steps (minimal):

| Step | Action                                  | Artifact                                                 | Pass criteria                                |
| ---- | --------------------------------------- | -------------------------------------------------------- | -------------------------------------------- |
| 1    | capture pre-run lineage snapshot        | lineage snapshot (before)                                | snapshot stored                              |
| 2    | run replay with pinned version + hashes | replay run logs                                          | `release.version` + `script.hash` (registry) |
| 3    | compare expected vs emitted lineage     | lineage diff report                                      | no unexpected edge loss                      |
| 4    | generate impact report                  | impact analysis report (Impact Analysis Report Template) | approvals captured                           |
| 5    | validate data/quality                   | checksum + `quality.pass`                                | pass                                         |
| 6    | publish updated data map snapshot       | lineage snapshot (after)                                 | staleness \<= SLA                            |

Notes:

- Use `inputs/outputs` to compute expected edges.
- Impact reports are metadata-driven; no script content required.
- Attach lineage diff and impact report IDs to the PIT recovery audit event.

### Recovery Parameter Examples - PIT

> **Goal**: Provide concrete parameter sets for common recovery cases.

1. **Late arrivals replay**

```text
backfill.window=2024-01-01/2024-01-02
backfill.event_window=PT6H
backfill.max_runs=8
checkpoint.freeze=true
```

1. **CDC gap repair**

```text
backfill.window=2024-01-10/2024-01-12
backfill.event_window=PT24H
checkpoint.reset=true
partition.key=ds
partition.value=2024-01-10
```

1. **Snapshot restore**

```text
backfill.window=2024-01-05/2024-01-05
checkpoint.freeze=true
```

Notes:

- Always add `release.version` and `ownership.team` tags on the run.
- For multi-partition repair, expand `partition.value` list via orchestrator tags.

### Recovery Acceptance Criteria - PIT

> **Goal**: Define what "done" means for PIT recovery.

Acceptance criteria:

- PIT invariants pass (`no overlap`, `single current row`, `version monotonic`).
- `pit.gap.count` is 0 for the repaired window.
- Snapshot checksum matches zipper for repaired partitions.
- `quality.pass=true` for the recovery run.
- CDC lag returns below `obs.freshness_sla_s`.

### Recovery Audit Event Template

> **Goal**: Standardize audit fields for PIT recovery runs.

| Field             | Type | Example                 | Notes                     |
| ----------------- | ---- | ----------------------- | ------------------------- |
| `event`           | str  | `pit.recovery`          | fixed name                |
| `release.version` | str  | `2.1.0`                 | pipeline version          |
| `run_id`          | str  | `run_20240101_001`      | orchestrator id           |
| `window`          | str  | `2024-01-01/2024-01-02` | `backfill.window`         |
| `event_window`    | str  | `PT6H`                  | `backfill.event_window`   |
| `script.hash`     | str  | `sha256:...`            | script registry integrity |
| `ownership.team`  | str  | `data-platform`         | owner                     |
| `result`          | str  | `success`               | `success`/`fail`          |

Notes:

- Emit as part of audit sink and as a lineage event when available.
- Store in append-only sink.

### Post-Recovery Reconciliation - Checklist

> **Goal**: Ensure data correctness after PIT recovery.

Checklist:

- Fact vs dimension as-of joins return expected row counts.
- Snapshot checksum matches zipper for repaired partitions.
- `pit_keys` rebuilt for affected `as_of_ts` ranges.
- Downstream aggregates revalidated for impacted windows.
- No unexpected deltas in `data.volume.rows`.

### Recovery Result Notice - Template

> **Goal**: Provide a standard communication for recovery outcomes.

Template:

```text
Title: PIT Recovery Completed - {pipeline_name}
Window: {backfill.window} (event window {backfill.event_window})
Impact: {datasets} affected; {rows} rows reprocessed
Result: {success/fail}; invariants={pass/fail}; checksum={pass/fail}
Version: release={release.version}, script={script.hash} (registry)
Owner: {ownership.team}; Incident: {incident_id}
```

Notes:

- Send to affected stakeholders and archive with audit logs.
- Include expected SLA impact and any remaining gaps.

## Data Platform - PIT and CDC - CDC Merge and Checkpointing

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [CDC Merge and Checkpointing](#cdc-merge-and-checkpointing)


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

Moved to [Data Platform - PIT and CDC - CDC Merge and Checkpointing
Appendix](09_CDC_MERGE_CHECKPOINT_APPENDIX.md) for:

- Stream/table checkpoint consistency and idempotency patterns.
- Retry/replay, watermark, rollback, and repair runbooks.
- Production merge templates and validation checklists.

## Data Platform - PIT and CDC - Query and Failure Handling

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [PIT Query and Serving](#pit-query-and-serving)
- [CDC Failure Handling and Controls](#cdc-failure-handling-and-controls)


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

1. **PIT keyset table** (stable, scalable)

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
- If `table_name` is stored as SYMBOL elsewhere, cast to string here or use a SYMBOL-hash meta
  database.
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

## Data Platform - RDBMS CDC to PIT PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (RDBMS CDC to PIT)](#poc-dsl-rdbms-cdc-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Show Stage 1 CDC + PIT behavior for A-share daily bars with a MySQL-style RDBMS source
> and a DolphinDB PIT sink.

This PoC demonstrates a CDC event stream extracted from an RDBMS (`source.type = rdbms`) merged into
a PIT zipper table written to DolphinDB (`sink.type = dolphindb`). A checkpoint file is written
alongside the PIT sink.


## Capability Statement

- `source.type = rdbms` + `source.table` + `resource.uri` describe CDC extraction (MySQL-style).
- `checkpoint.*` metadata captures resume state for CDC.
- PIT merge produces a zipper table with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted as a file sink for audit and replay.
- CDC + PIT are Stage 1 deliverables (see
  [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)](../00_INTRO/02_OVERVIEW/16_EXECUTION_ROADMAP_QUANT_PLATFORM_BATCH_FIRST_PIT_REQUIRED.md)).


## PoC DSL (RDBMS CDC to PIT)

File: `examples/cdc_and_pit/cdc_to_pit.py`

```python
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

extract = extract_step(
    name="extract_cdc",
    source=rdbms_source(table="cdc_events", database="/tmp/cdc.db"),
    outputs=("bars_cdc",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/market/cdc_events@v1",
        SQL_DIALECT: "mysql",
        SQL_PARAMS: {
            "start_ts": "2026-01-02T00:00:00",
            "end_ts": "2026-01-03T00:00:00",
        },
        "checkpoint.key": "a_share_daily_bars:cdc",
        "checkpoint.store.type": "file",
        "checkpoint.store.uri": "/tmp/cdc_checkpoint.json",
    },
)


@step(name="merge_zipper", inputs=("bars_cdc",), outputs=("merge_output",))
def merge_zipper(events): ...


spec = pipeline("a_share_daily_cdc_pit").steps(extract, merge_zipper, ...).build()
```


## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.cdc_and_pit.cdc_to_pit
```


## Execution Notes

- SQLite is used as a stand-in for MySQL in the PoC.
- CDC event ordering is `(pk, source_ts, source_seq)` to keep merges deterministic.
- PIT zipper rows track `valid_from_ts`/`valid_to_ts` with `is_current` for as-of queries.


## Evidence Bundle

- Example file: `examples/cdc_and_pit/cdc_to_pit.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_cdc_pit_poc_example`

## Data Platform - Multi-source PIT PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Multi-source to PIT)](#poc-dsl-multi-source-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Show Stage 1 multi-source fusion (RDBMS + CSV) feeding CDC/PIT zipper output for A-share
> daily bars.

This PoC demonstrates two upstream sources (RDBMS + CSV) normalized into a CDC event stream, merged
into a PIT zipper table written to DolphinDB (`sink.type = dolphindb`). Checkpoint and
reconciliation metrics are emitted as file sinks alongside the zipper output.


## Capability Statement

- `source.type = rdbms` + `source.type = file` demonstrate multi-source ingestion.
- Normalization merges rows into CDC events with `source_ts`, `source_seq`, and `ingest_ts`.
- PIT merge produces a zipper table with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted as a file sink for audit and replay.
- Reconciliation metrics capture overlap keys and latest-source dominance.


## PoC DSL (Multi-source to PIT)

File: `examples/data_fusion/multi_source_pit.py`

```python
from di_effect_data.io_spec.files import file_source
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

extract_rdbms = extract_step(
    name="extract_rdbms",
    source=rdbms_source(table="daily_bars", database="/tmp/a_share_daily_bars.db"),
    outputs=("bars_rdbms",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1",
        SQL_DIALECT: "mysql",
    },
)

extract_csv = extract_step(
    name="extract_csv",
    source=file_source(path="/tmp/a_share_daily_bars.csv", fmt="csv"),
    outputs=("bars_csv",),
)


@step(
    name="normalize_events", inputs=("bars_rdbms", "bars_csv"), outputs=("cdc_payload",)
)
def normalize_events(rdbms_rows, csv_rows): ...


spec = (
    pipeline("a_share_daily_multi_source_pit")
    .steps(extract_rdbms, extract_csv, normalize_events, ...)
    .build()
)
```


## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.data_fusion.multi_source_pit
```


## Execution Notes

- SQLite is used as a stand-in for MySQL in the PoC.
- CDC normalization is handled by `di_effect_data.fusion.build_multi_source_cdc_payload`.
- PIT merge + checkpointing uses `di_effect_data.cdc.merge_cdc_events` and
  `di_effect_data.cdc.build_checkpoint`.
- Metrics are stored in `cdc_metrics.json` to prove multi-source overlap handling.


## Evidence Bundle

- Example file: `examples/data_fusion/multi_source_pit.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_multi_source_pit_example`

## Data Platform - Binlog CDC to PIT PoC

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Binlog CDC to PIT)](#poc-dsl-binlog-cdc-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)


## Purpose

> **Goal**: Show Stage 1 CDC via binlog-style events feeding a PIT zipper output.

This PoC simulates MySQL row-based binlog events (write/update/delete) as JSONL records. The binlog
reader maps each row event into CDC events, routes events per table, fans out into per-table PIT
zipper outputs (daily bars + fundamentals), writes per-table checkpoint files for resume/replay,
emits a stream checkpoint (binlog cursor), and emits CDC lag/ops metrics for validation.


## Capability Statement

- `source.type = binlog` + `source.format = binlog-jsonl` demonstrates binlog CDC ingestion.
- `source.pk` is required and supports a per-table mapping (`daily_bars`/`fundamentals`) for primary
  keys.
- Binlog row events are mapped to CDC ops (`c/u/d`) with `source_ts` and `source_seq`.
- Binlog `binlog_file` + `log_pos` are normalized into a monotonic `source_seq`.
- PIT merge produces zipper tables (`daily_bars_zipper`, `fundamentals_zipper`) with
  `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted per table for audit and replay (includes last binlog file/pos).
- Stream checkpoint captures the last binlog cursor across all tables.
- CDC metrics (`cdc_metrics.json`) capture op counts, lag seconds, table counts, and binlog file
  counts.
- Built-in IO registration: `register_binlog_io(io_manager)` in
  `di_effect_dataeng.io_connectors.registry`.


## PoC DSL (Binlog CDC to PIT)

File: `examples/cdc_and_pit/binlog_realtime.py`

```python
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step
from di_effect_dataeng.io_connectors.registry import register_binlog_io

extract = extract_step(
    name="extract_binlog",
    source={
        "source.type": "binlog",
        "source.path": "/tmp/binlog.jsonl",
        "source.format": "binlog-jsonl",
        "source.pk": {"daily_bars": "bar_id", "fundamentals": "report_id"},
    },
    outputs=("cdc_events",),
    metadata={
        "checkpoint.key": "a_share_daily_bars:binlog",
        "checkpoint.store.type": "file",
        "checkpoint.store.uri": "/tmp/cdc_checkpoint.json",
    },
)


@step(name="merge_daily_bars_zipper", inputs=("cdc_events",), outputs=("bars_merge",))
def merge_daily_bars_zipper(events): ...


spec = (
    pipeline("a_share_binlog_cdc_pit")
    .steps(
        extract,
        route_events,
        merge_daily_bars_zipper,
        merge_fundamentals_zipper,
        select_metrics,
        select_stream_checkpoint,
        ...,
    )
    .build()
)
```

Optional binlog params (via `source.params`):

- `binlog.ingest_lag_s`: integer lag applied when `ingest_ts` is missing (default: `1`).
- `binlog.seq_multiplier`: override binlog sequence multiplier (default: `1_000_000`).


## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.cdc_and_pit.binlog_realtime
```


## Execution Notes

- The JSONL payload mirrors MySQL row-based binlog events (`write_rows`, `update_rows`,
  `delete_rows`).
- Each row event is mapped to CDC `op` values (`c/u/d`) with a deterministic ordering.
- Binlog rotation is simulated by switching `binlog_file` values to validate ordering across files.
- A routing step splits CDC events by table before each table-specific merge.
- Daily bars + fundamentals are merged into separate zipper tables with the same PIT rules.
- Metrics are written to `cdc_metrics.json` to verify lag/op counts and table/binlog distribution.
- Stream checkpoint (`cdc_checkpoint_stream.json`) captures the resume cursor for the binlog stream.
- Checkpoint consistency is validated: stream cursor >= each table cursor and equals the max table
  cursor for this batch.


## Evidence Bundle

- Example file: `examples/cdc_and_pit/binlog_realtime.py`
- Smoke test:
  `tests/integration/data_platform/test_data_platform_examples.py::test_binlog_cdc_pit_example`

## Data Platform - PIT and CDC - PIT for A-Share Fundamentals (Three Statements)

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Problem](#problem)
- [Data Model (Three Statements)](#data-model-three-statements)
- [PIT Window Definition](#pit-window-definition)
- [Join With Prices](#join-with-prices)
- [Implementation Evidence](#implementation-evidence)
- [PIT for Overwrite Snapshots (CDC + Zipper)](#pit-for-overwrite-snapshots-cdc--zipper)


## Problem

CDC-style PIT zipper tables are not always the real pain point for mid/low frequency quant research.
The dominant PIT challenge is **publish date** alignment between fundamentals and price bars:

- Fundamentals are overwritten upstream.
- Analysts backtest on trade dates, not ingestion timestamps.
- We need a stable "as-of" view for every trade date.


## Data Model (Three Statements)

Each table provides a report and announcement date:

- `income_statement(symbol, report_end, ann_date, net_income, ...)`
- `balance_sheet(symbol, report_end, ann_date, total_equity, ...)`
- `cashflow_statement(symbol, report_end, ann_date, operating_cashflow, ...)`

We build a **fundamentals view** keyed by:

```text
symbol + report_end + ann_date
```


## PIT Window Definition

For each symbol:

- `valid_from = ann_date`
- `valid_to = next_ann_date` (exclusive)
- last record has `valid_to = null`

This captures the "as-of" semantics used by research and backtests.


## Join With Prices

For each daily trade date:

```text
valid_from <= trade_date < valid_to
```

This produces a PIT-consistent factor dataset without CDC zipper mechanics.


## Implementation Evidence

See:

- `examples/quant_scenarios/fundamental_pit.py`
- `tests/integration/data_platform/test_data_platform_examples.py` (a-share fundamental PIT test)


## PIT for Overwrite Snapshots (CDC + Zipper)

For overwrite-style snapshots (daily bars, positions, holdings), PIT is built by:

- Capturing CDC events for each overwrite.
- Maintaining a zipper table with `valid_from_ts` / `valid_to_ts`.
- Querying with `valid_from_ts <= as_of < valid_to_ts` to avoid look-ahead.


- `examples/quant_scenarios/daily_factor_pipeline.py`
- `docs/ssot/guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E.md`

## Data Platform - PIT and CDC - CDC Merge and Checkpointing Appendix

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - PIT and CDC](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Stream vs Table Checkpoint Consistency

Use two checkpoint levels:

- **Stream checkpoint**: global binlog/LSN cursor used to resume ingestion.
- **Table checkpoint**: per-table cursor used to validate PIT merges and gap repair.

Consistency rules:

- Stream checkpoint must be **>=** every table checkpoint (same ordering key).
- In a single batch fan-out, stream checkpoint should **equal** the max table checkpoint.
- If stream < any table, treat as inconsistent: roll back the table checkpoint or re-run merge.
- If table merges lag, do **not** advance stream checkpoint beyond the last fully merged event.


## CDC Idempotency - Event Log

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
- Store `table_name` as STRING in meta tables to keep a single STRING-hash meta DB; normalize SYMBOL
  names at write time.


## CDC Merge - Batch + Parallel Safety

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

- `pk_bucket` should be computed upstream (e.g., `pk_hash % worker_count`) to avoid
  non-deterministic sharding.
- Workers must not overlap `pk_bucket` ranges; this guarantees no write conflicts.
- Use the same `worker_count` for both CDC ingest and zipper merge workers.


## CDC Merge Template - Production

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
 `pk`payload`hash`valid_from_ts`valid_to_ts`is_current`version`op`source_ts`source_seq`ingest_ts,
 [STRING, STRING, STRING, TIMESTAMP, TIMESTAMP, BOOL, INT, SYMBOL, TIMESTAMP, LONG, TIMESTAMP]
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
 payload = per.payload[j]
 payload_hash = per.hash[j]
 if (op != `d and payload == cur_payload) { continue }
 cur_version = cur_version + 1
 row_payload = payload
 if (op == `d) { row_payload = "" }
 insert into ins values(pkVal, row_payload, payload_hash, per.source_ts[j], next_ts[j], j == n - 1, cur_version, op, per.source_ts[j], per.source_seq[j], per.ingest_ts[j])
 cur_payload = row_payload
 }
 }

 tableInsert(zipper, ins)
}
```

Notes:

- This reduces zipper updates to one close per `pk` and bulk inserts for new versions.
- Prefer `tableInsert` for partitioned tables to avoid local append overhead.
- If you need strict bitemporal correctness, prefer `(source_ts, source_seq)` ordering and dedup
  first.


## Retry/Replay Runbook - Compact

| Scenario      | Window                   | Action           | Safeguard            | Retention                   |
| ------------- | ------------------------ | ---------------- | -------------------- | --------------------------- |
| CDC retry     | last checkpoint -> now   | replay events    | dedup by `event_id`  | event log >= retry window   |
| CDC gap       | gap_start -> snapshot_ts | snapshot repair  | gap registry         | keep gap >= audit SLA       |
| Late arrivals | `backfill.event_window`  | reprocess window | idempotent sink      | keep checkpoints >= window  |
| Rebuild       | full history             | rebuild zipper   | checksum vs snapshot | keep snapshots >= retention |

Notes:

- Checkpoints are authoritative for resume; snapshots are authoritative for repair.
- Keep event log, checkpoints, and gap registry aligned to the same retention policy.


## Zipper Validation - Minimal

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


## CDC Watermark and Late Buffer - Minimal Schema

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
 `event_id`table_name`pk`op`payload`hash`source_ts`source_seq`ingest_ts,
 [STRING, STRING, STRING, STRING, STRING, STRING, TIMESTAMP, LONG, TIMESTAMP]
)
db_meta.createPartitionedTable(late_schema, `cdc_late_buffer, `table_name)
```

Notes:

- Cast SYMBOL fields (`table_name`, `op`) to STRING on insert (see streaming merge snippet).
- Keep meta table retention aligned with backfill SLA.


## Streaming Merge - Watermark + Late Arrivals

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
 payload,
 hash,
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


## Watermark Commit - Atomic-ish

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


## Watermark + Checkpoint Consistency Matrix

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


## Checkpoint Rollback + Replay - Minimal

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


## Late Buffer Audit + Cleanup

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


## Late Buffer Trigger - Policy

| Signal             | Condition        | Action              | Guardrail        |
| ------------------ | ---------------- | ------------------- | ---------------- |
| `late.count`       | > 1e6            | trigger replay      | cap per-run      |
| `late.max_age`     | > 24h            | trigger replay      | alert on failure |
| `late.growth_rate` | rising 3 windows | widen watermark lag | preserve SLA     |

Notes:

- Use the smallest replay window that fixes the observed drift.
- Prefer replay off-peak to reduce zipper contention.


## Snapshot Repair - Dry-Run Diff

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


## Late Event Repair - Targeted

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
