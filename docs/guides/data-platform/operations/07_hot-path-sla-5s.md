# Data Platform - Operations Runbook - Hot Path SLA (5s)

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Operations](../operations.md)
- **Back**: [Operations](../operations.md)

---

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

- [Scope](#scope)

- [SLOs and Budget](#slos-and-budget)

- [Error Budget and Go-No-Go (Minimal)](#error-budget-and-go-no-go-minimal)

- [Signals and Dashboards](#signals-and-dashboards)

- [Alert Tiering](#alert-tiering)

- [Consumer SLO Mapping](#consumer-slo-mapping)

- [Dataset Overrides](#dataset-overrides)

- [Audit Payload Template](#audit-payload-template)

- [Data Map Status Template](#data-map-status-template)

- [Dataset Health Score](#dataset-health-score)

- [Health Alert Routing (Minimal)](#health-alert-routing-minimal)

- [Backlog Limit Baselines](#backlog-limit-baselines)

- [Override Approval Checklist](#override-approval-checklist)

- [Escalation Playbook](#escalation-playbook)

- [Incident Communications](#incident-communications)

- [Degradation Ladder](#degradation-ladder)

- [Backfill and Reconcile](#backfill-and-reconcile)

- [Failover and Resilience](#failover-and-resilience)

- [Daily Checklist](#daily-checklist)

- [Ownership and On-Call](#ownership-and-on-call)

- [Related References](#related-references)

---

## Scope

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Define the centralized hot path SLA runbook for quant workloads.

Applies to:

- L1 centralized hot path (tick/quote/snapshot + minute bars).
- Central backhaul from colo feeds (L0 is out of scope).
- Multi-tenant production workloads (research, trading, risk, reporting).

Does not cover:

- L0 colo ultra-low latency systems.
- L3 batch-only datasets (covered in PIT/CDC operations docs).

---

## SLOs and Budget

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Fix the SLA and enforce a strict latency budget.

SLO targets:

| Dataset             | SLA target               | Notes                 |
| ------------------- | ------------------------ | --------------------- |
| tick/quote/snapshot | \<= 5s end-to-end        | event_time -> publish |
| minute_base v0      | \<= 5s after minute end  | strict publish window |
| minute_patch        | \<= 60s after late event | patch is append-only  |
| L2 intraday enrich  | \<= 5 min                | may patch L1 outputs  |
| L3 finalize         | T+0/T+1                  | PIT correctness gate  |

Budget allocation (P99, example):

- ingest/backhaul \<= 1.5s
- normalize + dedupe \<= 0.7s
- aggregate + write \<= 2.0s
- publish \<= 0.8s

Notes:

- If any stage exceeds budget for 3 consecutive windows, trigger degradation.
- L3 finalization can lag without violating L1 SLA.
- Track stage timing where available so budgets are observable, not inferred.

---

## Error Budget and Go-No-Go (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Tie hot path changes to SLA compliance and prevent slow drift.

Error budget (example, monthly):

- Window: 1 minute.
- Target: 99.9% of windows meet `hot.e2e_latency_ms` p99 \<= 5000 and `hot.publish_error_rate` \<=
  1%.
- Budget: `total_windows * 0.1%` (20 trading days * 390 minutes = 7800 windows -> 7-8 windows).
- Track by dataset when possible; roll up by `catalog.tier`.

Budget burn actions (minimal):

| Condition                          | Action                                                      |
| ---------------------------------- | ----------------------------------------------------------- |
| > 50% budget burn before mid-month | freeze non-critical changes; require approval for overrides |
| > 80% budget burn                  | no-go for new releases; prefer degradation ladder           |
| >= 100% budget burn                | declare incident; reduce scope until stable                 |

Go/No-Go checklist (major change or new dataset):

| Gate              | Threshold                                       | Evidence                               |
| ----------------- | ----------------------------------------------- | -------------------------------------- |
| L1 P99 coverage   | \<= 5s for >= 95% trading windows (last 5 days) | hot path dashboard                     |
| Patch backlog     | \<= tier threshold for >= 95% windows           | patch backlog panel                    |
| PIT reconcile     | diff \<= 0.5% for last backfill window          | PIT report                             |
| Failover drill    | RTO \<= 60s, no data gap                        | drill record (see reliability runbook) |
| Runbook readiness | on-call + rollback plan approved                | audit event                            |

Notes:

- Use `catalog.tier` to tighten thresholds for gold datasets.
- If any P1 incident is active, default to no-go.

---

## Signals and Dashboards

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Monitor the hot path with a minimal, actionable signal set.

Latency and freshness:

- `hot.e2e_latency_ms` (p95, p99)
- `hot.minute_publish_delay_ms`
- `stream.watermark_lag_ms`
- `stream.ingest_lag_ms`

Throughput and backpressure:

- `hot.events_per_s`
- `stream.backpressure_ratio`
- `ddb.write_rows_s`

Reliability:

- `hot.publish_error_rate`
- `patch.backlog_rows`
- `patch.max_version_gap`

Dashboards:

- Hot path SLA (latency + freshness).
- Patch backlog and late-event rate.
- DolphinDB write health (latency, failures).
- Consumer lag (Kafka/Redis offsets).

---

## Alert Tiering

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Keep paging aligned to business impact.

| Severity | Trigger                                        | Action               | Owner          |
| -------- | ---------------------------------------------- | -------------------- | -------------- |
| P1       | `hot.e2e_latency_ms` p99 > 5000 for 3 windows  | page + degrade       | ops + platform |
| P1       | `hot.publish_error_rate` > 1% for 2 windows    | page + failover      | ops            |
| P2       | `stream.watermark_lag_ms` > 3000 for 5 windows | ticket + tune        | platform       |
| P2       | `patch.backlog_rows` > threshold               | ticket + batch patch | data eng       |
| P3       | `stream.backpressure_ratio` > 1.0 for 10 min   | notify + rebalance   | ops            |

Notes:

- Always include `release.version` and `ownership.team` in alert payloads.
- Suppress duplicates within a 10-15 min debounce window.

---

## Consumer SLO Mapping

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Tie consumer expectations to tiered alert thresholds.

Consumer to tier:

| Consumer            | Tier   | Primary signals                                     |
| ------------------- | ------ | --------------------------------------------------- |
| Live trading        | Gold   | `hot.e2e_latency_ms`, `hot.publish_error_rate`      |
| Risk                | Gold   | `hot.minute_publish_delay_ms`, `patch.backlog_rows` |
| Research (analysis) | Silver | `hot.e2e_latency_ms`, `stream.watermark_lag_ms`     |
| Mining              | Silver | `patch.backlog_rows`, `stream.backpressure_ratio`   |
| Reporting           | Bronze | `hot.publish_error_rate`, `patch.backlog_rows`      |

Tier thresholds (defaults):

| Tier   | P99 e2e latency      | Publish error rate | Patch backlog | Action         |
| ------ | -------------------- | ------------------ | ------------- | -------------- |
| Gold   | > 5s for 3 windows   | > 1% for 2 windows | > 100k rows   | page + degrade |
| Silver | > 15s for 5 windows  | > 2% for 3 windows | > 300k rows   | ticket + tune  |
| Bronze | > 60s for 10 windows | > 5% for 5 windows | > 1M rows     | notify         |

Notes:

- `catalog.tier` selects the default thresholds.
- Override per dataset when business impact is higher or lower.

---

## Dataset Overrides

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Allow per-dataset SLO adjustments without breaking policy.

Override rules:

- Use `catalog.tier` as the default and override only with approval.
- Overrides must be time-bounded (expiry date) and recorded in audit events.
- Do not lower SLOs for gold datasets without a published remediation plan.

Required metadata for overrides:

- `dataset.id`, `catalog.tier`, `ownership.team`
- `obs.freshness_sla_s` (new target)
- `sla.max_duration_s` (runtime cap)
- `release.version` (scope of change)

Override example (temporary relax):

```yaml
metadata:
  dataset.id: ds://market/minute_rt
  catalog.tier: gold
  obs.freshness_sla_s: 10
  sla.max_duration_s: 600
  ownership.team: platform
  release.version: 2026.1
```

Audit expectations:

- Emit `audit.slo_override_requested` and `audit.slo_override_approved`.
- Record expiry date and rollback plan in the audit payload.
- Revert to tier defaults after the expiry window.

---

## Audit Payload Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Standardize audit events for SLO overrides and incident actions.

Example payload (override approval):

```json
{
  "event": "audit.slo_override_approved",
  "dataset_id": "ds://market/minute_rt",
  "catalog_tier": "gold",
  "requested_freshness_sla_s": 10,
  "previous_freshness_sla_s": 5,
  "reason": "temporary market data burst",
  "approver": "governance-oncall",
  "expiry": "2026-02-15T00:00:00Z",
  "rollback_plan": "restore tier defaults and backfill 1d",
  "release_version": "2026.1",
  "ownership_team": "platform"
}
```

Checklist (minimum fields):

- `event` name and timestamp
- dataset id and tier
- previous vs new SLOs
- approver + expiry
- rollback plan
- release version and ownership team

---

## Data Map Status Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Keep the data map aligned with hot path health.

Status update payload (example):

```json
{
  "id": "ds://market/minute_rt",
  "tier": "gold",
  "status": "yellow",
  "reason": "minute publish delay > 5s for 3 windows",
  "freshness_sla_s": 5,
  "freshness_p99_s": 8,
  "quality_pass": true,
  "lineage_coverage_pct": 0.97,
  "last_refresh_ts": "2026-02-10T03:10:00Z",
  "release_version": "2026.1",
  "owner": "platform"
}
```

Update rules:

- Set `status=red` on P1 incidents or `quality.pass=false`.
- Set `status=yellow` during degradation or active backfill.
- Set `status=green` after 3 clean windows and backfill completion.

Cadence:

- Update on each P1/P2 incident, backfill completion, and daily close.

---

## Dataset Health Score

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Provide a single numeric health signal for dashboards and policy gating.

Inputs (minimum set):

- `hot.e2e_latency_ms` p99 vs `obs.freshness_sla_s`
- `hot.minute_publish_delay_ms` p99 vs `obs.freshness_sla_s`
- `quality.pass` and `quality.error_rate`
- `patch.backlog_rows` vs dataset backlog limit
- `lineage_coverage_pct` or `completeness_pct`

Scoring rubric (default weights):

| Component | Weight | Mapping (0..1)                                                            |
| --------- | ------ | ------------------------------------------------------------------------- |
| Latency   | 0.30   | 1 if p99 \<= SLA, linear to 0 at 2x SLA                                   |
| Freshness | 0.25   | 1 if publish_delay \<= SLA, linear to 0 at 2x SLA                         |
| Quality   | 0.25   | 0 if `quality.pass=false`, else `1 - min(1, error_rate / max_error_rate)` |
| Backlog   | 0.10   | `1 - min(1, backlog_rows / backlog_limit)`                                |
| Coverage  | 0.10   | `lineage_coverage_pct` (or `completeness_pct`)                            |

Score calculation (example):

- `score = round(100 * sum(component * weight), 0)`
- If `quality.pass=false` or PIT invariant fails, force `score=0`.

Status mapping (defaults):

| Tier   | Green | Yellow | Red  |
| ------ | ----- | ------ | ---- |
| Gold   | >= 90 | 75-89  | < 75 |
| Silver | >= 85 | 70-84  | < 70 |
| Bronze | >= 80 | 65-79  | < 65 |

Payload fields (data map update):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "health_score": 92,
  "health_components": {
    "latency": 0.96,
    "freshness": 0.94,
    "quality": 1.0,
    "backlog": 0.88,
    "coverage": 0.98
  },
  "health_status": "green",
  "catalog_tier": "gold",
  "last_refresh_ts": "2026-02-10T03:10:00Z",
  "release_version": "2026.1",
  "ownership_team": "platform"
}
```

Usage rules:

- Use `health_score` for dashboard ranking and override review.
- Tie `health_status` to `status` in the data map; red status triggers P1 or P2 based on tier.
- Dataset owners can override weights only with governance approval.
- If the dataset has no patch tables, drop the backlog component and renormalize weights.

---

## Health Override Usage (Local)

> **Goal**: Generate and apply health overrides for data map snapshots.

Workflow (minimal):

- Quick path (overrides + snapshot): `python -m tools.data_map.scripts.run_local`
- Serve the local API (optional): `python -m tools.data_map.scripts.run_local --serve --port 8000`
- Manual override flow:
  - Generate overrides: `python -m tools.data_map.scripts.generate_health_overrides`
  - Apply overrides: set `DI_EFFECT_DATA_MAP_HEALTH_PATH` to a JSON/TOML file (for example
    `var/tools/data_map/health_overrides.json`) and run
    `python -m tools.data_map.scripts.generate_snapshot`
- Seed overrides: `examples/governance_and_quality/data_map_health_overrides.sample.toml`

Schema reference:
[Data Map Health Extension (Optional)](../appendix.md#data-map-health-extension-optional).
Governance anchor:
[Data Map Health Extensions - Hot
Path](../governance-observability.md#data-map-health-extensions---hot-path).

---

## Health Alert Routing (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Route alerts based on health status without changing runbook logic.

Routing defaults:

| Status | Score | Example trigger            | Response target               |
| ------ | ----- | -------------------------- | ----------------------------- |
| green  | >= 90 | all SLAs met               | routine monitoring            |
| yellow | 75-89 | P99 near threshold         | acknowledge within 30 minutes |
| red    | < 75  | SLA breach or quality fail | mitigate within 5 minutes     |

Notes:

- Alert thresholds must match the runbook and tier rules.
- `status` is for routing only; mitigation follows the runbook playbook.

---

## Backlog Limit Baselines

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Define default `backlog_limit_rows` values for patch backlog health scoring.

Defaults (minute_patch):

| Tier   | backlog_limit_rows | Notes                                 |
| ------ | ------------------ | ------------------------------------- |
| Gold   | 100000             | align with P1 patch backlog threshold |
| Silver | 300000             | align with P2 patch backlog threshold |
| Bronze | 1000000            | align with P3 patch backlog threshold |

Rules:

- `backlog_limit_rows` is stored in catalog or data map config, not as a policy key.
- For datasets without patch tables, set `backlog_limit_rows=0` and omit backlog scoring.
- Overrides require the same approval path as SLO overrides and must be time-bounded.

---

## Sizing Heuristic (Minute Patch)

> **Goal**: Scale `backlog_limit_rows` to dataset size when symbol coverage is known.

Heuristic:

```text
backlog_limit_rows = active_symbols * allowed_backlog_minutes
```

Suggested `allowed_backlog_minutes`:

| Tier   | Minutes | Notes                               |
| ------ | ------- | ----------------------------------- |
| Gold   | 20      | aligns with 5s SLA + fast recovery  |
| Silver | 60      | aligns with P2 patch backlog window |
| Bronze | 200     | best-effort, non-critical           |

Example (5,000 symbols, gold):

```text
backlog_limit_rows = 5000 * 20 = 100000
```

Notes:

- Use `active_symbols` per market or per tenant if isolation is required.
- For non-minute patch tables, use `active_keys * allowed_backlog_windows` where the window matches
  the patch interval.

### Dataset-Class Baselines

> **Goal**: Provide quick defaults by dataset class when symbol coverage is unknown.

Defaults (rows):

| Dataset class    | Gold   | Silver | Bronze  | Notes                                   |
| ---------------- | ------ | ------ | ------- | --------------------------------------- |
| tick/quote patch | 200000 | 600000 | 2000000 | high volume, patch only for late/repair |
| snapshot patch   | 120000 | 360000 | 1200000 | aligns to 1-3 hours of late snapshots   |
| minute patch     | 100000 | 300000 | 1000000 | aligns to tier thresholds               |

Guardrails:

- Do not set `backlog_limit_rows` below the tier thresholds in the alert table.
- For multi-market datasets, use the highest-volume market as the baseline or split by market.
- Re-evaluate quarterly or after a 2x change in `hot.events_per_s`.

---

## Override Approval Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Ensure overrides are safe, time-bound, and reversible.

Approval checklist:

- Owner request includes impact, scope, and duration.
- `dataset.id`, `catalog.tier`, and `ownership.team` are present.
- New SLOs and runtime caps are defined (`obs.freshness_sla_s`, `sla.max_duration_s`).
- Rollback plan and backfill window are specified.
- Audit events (`audit.slo_override_requested`, `audit.slo_override_approved`) recorded.
- Expiry date set and review scheduled.

Rollback gates:

- Restore tier defaults after expiry or upon P1 breach.
- Run PIT backfill for affected window if needed.
- Update data map status to green after 3 clean windows.

---

## Escalation Playbook

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Standardize response for hot path incidents.

P1 (SLA breach, publish errors):

1. Page ops + platform; declare incident.
1. Apply degradation ladder step 1-2 immediately.
1. Trigger failover if source or storage errors persist.
1. Notify trading + risk stakeholders within 15 minutes.

P2 (lag or backlog growth):

1. Open ticket; assign platform + data engineering.
1. Tune watermarks, scale consumers, or batch patch writes.
1. Schedule backfill if backlog persists beyond 60 minutes.

P3 (non-critical drift):

1. Notify owner; track in weekly report.
1. Document root cause and prevention steps.

Closure criteria:

- `hot.e2e_latency_ms` p99 back within tier target.
- `hot.publish_error_rate` below threshold.
- Patch backlog cleared or backfill scheduled with evidence.

---

## Incident Communications

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Keep stakeholders informed without slowing response.

Initial notice (P1/P2):

- Audience: trading, risk, platform, ops.
- Timing: within 15 minutes of incident start.
- Content: dataset, tier, impact, mitigation step, next update time.

Update cadence:

- P1: every 30 minutes until stable.
- P2: every 2 hours or on state change.
- P3: weekly summary only.

Closure notice:

- Include incident window, root cause summary, and follow-up actions.
- Link to [Data Platform - Operations Runbook - Incident Template
  (Minimal)](06_incident-template.md) for the postmortem.

---

## Degradation Ladder

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Preserve the 5s SLA by reducing hot path work.

Ordered actions:

1. Drop heavy metrics from L1 (keep OHLCV only).
1. Increase watermark for late-event handling.
1. Batch patch writes (reduce patch frequency).
1. Defer L2 enrich and non-critical joins.
1. Trigger L3 backfill and reconcile.

Rules:

- Record each degradation action in the audit sink.
- Roll back degradations only after 3 clean windows.

---

## Backfill and Reconcile

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Recover correctness without breaking L1 SLA.

Trigger conditions:

- patch backlog exceeds threshold for N windows.
- `quality.pass=false` on hot path outputs.
- late-event volume exceeds the designed patch capacity.

Procedure (minimal):

1. Freeze patch writes for the affected window.
1. Recompute minute bars from tick/quote source for the window.
1. Write patch rows with incremented `patch_version`.
1. Validate `quality.pass` and PIT invariants.
1. Resume patch and update the data map status.

Notes:

- Keep backfill windows small and deterministic.
- Use PIT as the final authority for audit.

---

## Failover and Resilience

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Avoid single points of failure on the hot path.

Ingestion:

- Multi-source fallback (primary feed + backup transport).
- Consumer groups with N+1 capacity.

Storage:

- DolphinDB cluster redundancy and write retries.
- Raw hot feed archived to object storage for replay.

Orchestration:

- Dagster handles hot path streaming.
- Airflow handles scheduled backfill and reconciliation.

---

## Daily Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Keep operations predictable across trading days.

Pre-market:

- Verify ingestion health and offset movement.
- Check DolphinDB cluster capacity and write latency.
- Confirm hot path SLA dashboard is green.

Intraday:

- Watch p99 latency, watermark lag, and patch backlog.
- Apply degradation ladder when needed.
- Keep incident log updated for SLA violations.

Post-market:

- Run backfill for late-event windows.
- Validate PIT checks and data map status.
- Archive hot data per retention policy.

---

## Ownership and On-Call

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

> **Goal**: Make responsibilities explicit.

Ownership:

- Platform: hot path runtime, policy enforcement, SLA dashboards.
- Data engineering: ingestion pipelines, DolphinDB schemas, backfill.
- Infra/ops: cluster health, network, storage, on-call.
- Research/analysis: data product validation and quality acceptance.

On-call:

- Shared rotation during trading hours.
- P1 pages: ops + platform; P2: data engineering; P3: owner.

---

## Related References

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](#data-platform---operations-runbook---hot-path-sla-5s)

- [Data Platform - Streaming and Real-time](../streaming-realtime.md) - streaming and
  real-time

- [Data Platform - PIT and CDC - Operations and
  Recovery](../pit-cdc.md#data-platform---pit-and-cdc---operations-and-recovery) - PIT recovery

- [Data Platform - Operations Runbook - Reliability and
  Integration](04_reliability-and-integration.md) - reliability integration

- [tools/dagster/flows/repo.py](../../../../tools/dagster/flows/repo.py) - hot path L1
  skeleton job

- [tools/airflow/dags/hot_path_reconcile_dag.py](../../../../tools/airflow/dags/hot_path_reconcile_dag.py)
  \- L3 reconcile + PIT finalize DAG
