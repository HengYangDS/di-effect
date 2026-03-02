# Resolved Questions - Logic

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Provide clear decisions based on constraints and first principles.

Key takeaways:

- Decisions align with core constraints.
- Each choice has an explicit rationale.

| Question                  | Decision                                                                                                                          | Rationale                                         |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| Streaming/micro-batch     | use `PipelineSpec.mode` + `partition.*`/`checkpoint.*` (no core types)                                                            | preserve core purity, map to native orchestrators |
| Minimal runtime context   | `run_id`, `task_id`, `schedule_time`, `attempt`, `upstream_tasks`                                                                 | smallest set for trace/retry/lineage              |
| Minimal checkpoint schema | `checkpoint.key`, `checkpoint.store.type`, `checkpoint.store.uri`, `checkpoint.interval`                                          | replay/offsets without storage coupling           |
| Schema compatibility      | `schema.name`, `schema.version`, `schema.compatibility`, `schema.format`, `schema.registry`                                       | decouple registry, keep contracts auditable       |
| Default quality/backfill  | `quality.profile=standard`; require `backfill.window` or `backfill.event_window` + idempotent sinks                               | safety without early strictness                   |
| Parallel fan-out          | control via `resource.concurrency` or orchestrator pools                                                                          | prevent hidden contention                         |
| PII governance            | governance is extension; require `governance.classification` + `governance.redact_keys`                                           | policy enforcement external, metadata auditable   |
| SQL extraction            | `.sql` + `sql_step`/`extract_step` with `resource.uri` + optional `sql.dialect`; DI provides `SqlExecutor`; sinks via IO managers | analyst logic separated from credentials/policy   |
| DolphinDB ELT             | `.dos` + `dolphindb_step` with `resource.uri`; no DF materialization by default                                                   | in-db compute with lineage                        |
| Minimal app-layer ETL     | DSL sugar + metadata; providers/adapters own connectors/quality/lineage/orchestration                                             | code-as-config stays small                        |

Notes:

- `checkpoint.store.type=redis` is protocol-based; Redis-compatible engines (for example, Dragonfly)
  are valid drop-in options.
