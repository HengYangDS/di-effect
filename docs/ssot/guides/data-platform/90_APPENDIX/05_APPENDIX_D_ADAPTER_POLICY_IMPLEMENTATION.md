# Appendix D: Adapter Policy Implementation

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Show how policy keys map to each orchestrator.

Key takeaways:

- Mappings are adapter responsibilities.
- Core semantics remain unchanged.

| Policy Key                 | Airflow                   | Dagster                   | Prefect                   | DolphinScheduler          |
| -------------------------- | ------------------------- | ------------------------- | ------------------------- | ------------------------- |
| `resource.queue`           | `pool`                    | `run_tags`                | `work_pool`               | `worker_group`            |
| `resource.concurrency`     | `pool_slots`              | `max_concurrency`         | `concurrency_limit`       | `max_running`             |
| `sla.max_duration_s`       | SLA callback              | run alerts                | task/flow alerts          | timeout rule              |
| `partition.key`            | data interval             | partition key             | parameters                | complement                |
| `partition.granularity`    | schedule                  | partition definition      | schedule                  | schedule                  |
| `backfill.window`          | catchup range             | backfill partitions       | deployment run            | complement range          |
| `backfill.event_window`    | dataset window            | partition range           | deployment run            | complement range          |
| `backfill.max_runs`        | max active runs           | max concurrency           | concurrency limit         | max running               |
| `quality.profile`          | external operator         | external check            | external task             | external task             |
| `schema.*`                 | external registry         | external registry         | external registry         | external registry         |
| `trigger.type`             | dataset trigger or sensor | sensor                    | automation                | schedule or event         |
| `trigger.event`            | dataset or sensor id      | sensor name               | automation id             | event name                |
| `cache.*`                  | external cache wrapper    | external cache wrapper    | external cache wrapper    | external cache wrapper    |
| `lifecycle.retention_days` | external retention job    | external retention job    | external retention job    | external retention job    |
| `release.version`          | tags                      | run tags                  | tags                      | labels                    |
| `obs.freshness_sla_s`      | external monitor          | external monitor          | external monitor          | external monitor          |
| `obs.volume.*`             | external monitor          | external monitor          | external monitor          | external monitor          |
| `obs.drift.*`              | external monitor          | external monitor          | external monitor          | external monitor          |
| `sql.*`                    | external SQL runner       | external SQL runner       | external SQL runner       | external SQL runner       |
| `ddb.*`                    | external DolphinDB runner | external DolphinDB runner | external DolphinDB runner | external DolphinDB runner |
| `source.*`                 | external connector        | external connector        | external connector        | external connector        |
| `sink.*`                   | external connector        | external connector        | external connector        | external connector        |

Notes:

- Mappings are adapter responsibilities; core remains unchanged.
- External policies can be implemented via separate tasks or hooks.
- `backfill.dedup_key` and `backfill.late_policy` are enforced in adapter logic.

---
