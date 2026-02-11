# 05 Isolation and Ops: Job Governance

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
