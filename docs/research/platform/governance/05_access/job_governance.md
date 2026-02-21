# 05 Isolation and Ops: Job Governance

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-05.03 Job Orchestration and Dependency Governance

Goal: manage batch/replay/maintenance under unified SLA control.

Job types:

- ingest, transform, replay/patch, maintenance.

Metadata template:

| Field     | Meaning           | Example                        |
| --------- | ----------------- | ------------------------------ |
| job_id    | unique job id     | `job_minute_aggregate`         |
| job_type  | job type          | `transform`                    |
| schedule  | schedule          | `0 */1 * * *`                  |
| window    | processing window | `trade_date=today-1`           |
| pool      | resource pool     | `batch`                        |
| deps      | dependencies      | `ingest_tick_clean`            |
| sla_s     | SLA seconds       | `policy.sla.l2.baseline_s`     |
| retries   | retries           | `policy.job.retry_default`     |
| timeout_s | timeout           | `policy.job.timeout_s_default` |
| output    | output dataset    | `ds://market/minute_rt`        |

Registration example (JSON):

```json
{
  "job_id": "job_minute_aggregate",
  "job_type": "transform",
  "schedule": "0 */1 * * *",
  "window": "trade_date=today-1",
  "pool": "batch",
  "deps": ["job_tick_clean"],
  "sla_s": "policy.sla.l2.baseline_s",
  "retries": "policy.job.retry_default",
  "timeout_s": "policy.job.timeout_s_default",
  "output": "ds://market/minute_rt"
}
```

Notes:

- `window` must be derived from `calendar`.
- Critical jobs write `run_id` and `schema.version` for traceability.
- Resolve `sla_s` and `timeout_s` via tier rules GOV-11.06 in `docs/research/platform/governance/sections/11_tier_rules.md` and SLA baselines GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`.
