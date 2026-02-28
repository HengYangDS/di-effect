# Appendix G: Adapter Policy Snippets

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Demonstrate how adapters apply metadata keys.

Key takeaways:

- Examples are illustrative, not exhaustive.
- Mapping logic stays in adapter packages.

Examples:

- Airflow maps `resource.queue`/`resource.concurrency` to `task.pool`/`task.pool_slots`.
- Prefect maps `sla.max_duration_s` to `task.timeout_seconds`.
- Dagster maps `partition.key`/`partition.granularity` to
  `job.tags['partition'] = f'{key}:{granularity}'`.

Notes:

- The mapping logic belongs in adapter packages.
- Keep core and PipelineSpec immutable.

---
