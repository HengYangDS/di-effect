# 9. Orchestrator Implementation Checklist

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Map connector rules to orchestration behavior.

| Orchestrator     | Required mapping                       | Minimum enforcement       | Notes                                  |
| ---------------- | -------------------------------------- | ------------------------- | -------------------------------------- |
| Airflow          | retries + SLA + dataset inlets/outlets | preserve `inputs/outputs` | map pools to `resource.queue`          |
| Dagster          | op retry policy + assets               | preserve `inputs/outputs` | use asset checks for `quality.*`       |
| Prefect          | task retries + concurrency             | preserve `inputs/outputs` | tag with `ownership.team`              |
| DolphinScheduler | task retry + queue                     | preserve `inputs/outputs` | use worker groups for `resource.queue` |

Notes:

- Retries should not exceed connector retry budget.
- Export lineage via native dataset/asset metadata where possible.
