# Data Platform - PIT and CDC - Operations and Recovery

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Contents

- [PIT Operations and Risk Management](#pit-operations-and-risk-management)
- [PIT Recovery Workflow](#pit-recovery-workflow)

______________________________________________________________________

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

______________________________________________________________________

## PIT Recovery Workflow

### Recovery Parameter Template - PIT

> **Goal**: Standardize recovery parameters across orchestrators.

Key takeaways:

- Parameter names are stable across schedulers.
- Defaults are explicit and overrideable per env.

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

| Step | Action                                  | Artifact                            | Pass criteria                                |
| ---- | --------------------------------------- | ----------------------------------- | -------------------------------------------- |
| 1    | capture pre-run lineage snapshot        | lineage snapshot (before)           | snapshot stored                              |
| 2    | run replay with pinned version + hashes | replay run logs                     | `release.version` + `script.hash` (registry) |
| 3    | compare expected vs emitted lineage     | lineage diff report                 | no unexpected edge loss                      |
| 4    | generate impact report                  | impact analysis report (Appendix N) | approvals captured                           |
| 5    | validate data/quality                   | checksum + `quality.pass`           | pass                                         |
| 6    | publish updated data map snapshot       | lineage snapshot (after)            | staleness \<= SLA                            |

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

2. **CDC gap repair**

```text
backfill.window=2024-01-10/2024-01-12
backfill.event_window=PT24H
checkpoint.reset=true
partition.key=ds
partition.value=2024-01-10
```

3. **Snapshot restore**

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
Next: {monitoring_window} monitoring; {follow_up_actions}
```

Notes:

- Send to affected stakeholders and archive with audit logs.
- Include expected SLA impact and any remaining gaps.
