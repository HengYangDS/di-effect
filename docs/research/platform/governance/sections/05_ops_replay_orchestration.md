# 05 Isolation and Ops: Replay and Orchestration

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
