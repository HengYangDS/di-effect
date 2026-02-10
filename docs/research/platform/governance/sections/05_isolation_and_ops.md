# 05 Isolation and Ops

## 5.1 Multi-Tenant Isolation and Field-Level Enforcement

Execution flow:

1. Submit access request with `tenant_id`, `role`, `dataset_id`.
2. Approval generates a policy version with audit logs.
3. Enforce field filters and masking at view/API layers.
4. Periodic review and access revocation with compliance reports.

Isolation levels:

| Level | Method | Use case |
| --- | --- | --- |
| Physical | dedicated cluster/db | highly sensitive data |
| Logical | tenant_id + views | shared multi-tenant |
| Row-level | row filters | multi-business lines |
| Field-level | mask/allow lists | external or low-privilege |

Audit event (JSON):

```json
{
  "event_type": "access_grant",
  "tenant_id": "tenant_alpha",
  "role": "role:research",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "policy_version": "v3.2.1",
  "approved_by": "owner:governance",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Access changes must emit `access_grant/access_revoke` events.
- Enforce masking in service layers, not raw tables.

## 5.2 Replay/Patch/Revise Orchestration and Output Report

Job types:

| Type | Trigger | Goal | Pool |
| --- | --- | --- | --- |
| replay | historical recompute | batch replay consistency | batch |
| patch | late repair | L1/L2 correction | patch |
| revise | semantic revision | versioned outputs | batch |

Job fields:

- `run_id`, `dataset_id`, `window_start`, `window_end`.
- `job_type`, `priority`, `dry_run`, `approval_id`.
- `target_schema`, `target_version`, `result_uri`.

Output report (JSON):

```json
{
  "run_id": "replay_20260210_001",
  "dataset_id": "ds://market/minute_rt",
  "window": {"start": "2026-02-01", "end": "2026-02-07"},
  "rows_in": 120000000,
  "rows_out": 119998000,
  "pit_gap_count": 0,
  "quality_pass": true,
  "diff_count": 12,
  "checksum": "md5:xxxx",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Replay jobs must not consume L1 hot pools.
- Revision jobs keep prior versions with rollback windows.

## 5.3 Job Orchestration and Dependency Governance

Goal: manage batch/replay/maintenance under unified SLA control.

Job types:

- ingest, transform, replay/patch, maintenance.

Metadata template:

| Field | Meaning | Example |
| --- | --- | --- |
| job_id | unique job id | `job_minute_aggregate` |
| job_type | job type | `transform` |
| schedule | schedule | `0 */1 * * *` |
| window | processing window | `trade_date=today-1` |
| pool | resource pool | `batch` |
| deps | dependencies | `ingest_tick_clean` |
| sla_s | SLA seconds | 1800 |
| retries | retries | 2 |
| timeout_s | timeout | 3600 |
| output | output dataset | `ds://market/minute_rt` |

Registration example (JSON):

```json
{
  "job_id": "job_minute_aggregate",
  "job_type": "transform",
  "schedule": "0 */1 * * *",
  "window": "trade_date=today-1",
  "pool": "batch",
  "deps": ["job_tick_clean"],
  "sla_s": 1800,
  "retries": 2,
  "timeout_s": 3600,
  "output": "ds://market/minute_rt"
}
```

Notes:

- `window` must be derived from `calendar`.
- Critical jobs write `run_id` and `schema.version` for traceability.

## 5.4 Flow Control and Backpressure Strategy

Goal: protect L1 hot path during peak load and avoid cascading jitter.

Key signals:

- `backlog_rows`, `queue_len`, `watermark_lag_ms`, `publish_delay_ms`, `sub_error_rate`.

Actions:

- Mild: adjust allowed delay and watermark for short disorder.
- Moderate: degrade to OHLCV or top-of-book, pause heavy metrics.
- Severe: route to patch, freeze publish, trigger replay.

State model:

| State | Trigger | Action | Exit |
| --- | --- | --- | --- |
| normal | backlog < threshold | publish normally | - |
| warning | backlog rising | watermark tuning | 3 windows stable |
| degrade | latency exceeds | degrade output | backlog falling |
| recover | backfill done | resume publish | quality gate pass |

Notes:

- Each degradation emits audit events with start/end times.
- Align with runbook thresholds (see research runbooks).

## 5.5 Semantic Metric Definitions and Versioning

Goal: unify metric semantics across research/risk/trading.

Metric template:

| Field | Meaning | Example |
| --- | --- | --- |
| metric_id | metric identifier | `mkt.vwap_1m` |
| expr | expression | `sum(price*size)/sum(size)` |
| window | window | `1m` |
| grain | grain | `sym+minute` |
| unit | unit | `price` |
| owner | owner | `team:alpha` |
| version | version | `1.2.0` |
| inputs | datasets | `ds://market/tick_rt` |

Example (JSON):

```json
{
  "metric_id": "mkt.vwap_1m",
  "expr": "sum(price*size)/sum(size)",
  "window": "1m",
  "grain": "sym+minute",
  "unit": "price",
  "owner": "team:alpha",
  "version": "1.2.0",
  "inputs": ["ds://market/tick_rt"]
}
```

Notes:

- Metric changes require gate approvals and version bumps.
- Map metrics to serving tables or materialized views.

## 5.6 Query Governance and Resource Limits

Goal: protect clusters from low-quality queries and preserve L1.

Rules:

- Interactive queries include partition keys (`date`/`sym`).
- Enforce `limit` and `timeout_s` by default.
- Block cross-table full joins and unfiltered scans.

Quota example:

| Role | Concurrency | Max scan | Timeout | Notes |
| --- | --- | --- | --- | --- |
| role:trading | 20 | 2 GB | 5s | low latency |
| role:research | 10 | 20 GB | 60s | controlled |
| role:external | 5 | 1 GB | 10s | hard limits |

Notes:

- Register templated queries in `query_catalog`.
- Over-limit queries degrade or queue to protect hot paths.

## 5.7 Delivery Package and Self-Service Consumption

Package contents:

- Dataset contract (`dataset_contract.json`).
- Sample queries and usage guide (`README.md`).
- Evidence artifacts per 4.7 (`sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`).
- Access request and permission guide (`access_guide.md`).

Checklist:

| Item | Required | Notes |
| --- | --- | --- |
| contract | yes | aligned with `schema.version` |
| samples | yes | 3-5 typical queries |
| sla/quality | yes | last 7 days metrics |
| lineage | yes | complete inputs/outputs |
| runbook | optional | recommended for Gold |

Notes:

- Self-service requires rate limits and quota parameters.
- Package versions track dataset versions.

## 5.8 Security and Compliance Audit Report

Audit scope:

- access changes (`access_grant/access_revoke`).
- data exports and external sharing.
- high-risk queries and anomalies.

Report fields:

| Field | Meaning |
| --- | --- |
| report_period | reporting window |
| dataset_id | dataset |
| access_events | count of access changes |
| export_events | export count |
| anomalies | anomaly count |
| owner | owner |

Notes:

- Monthly reports archived for retention compliance.
- High-risk datasets may require weekly reporting.
