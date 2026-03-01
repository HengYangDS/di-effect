# Optional Adapter Hooks - Airflow/Dagster/Prefect/DolphinScheduler

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Orchestration Adapters](../03_ADAPTERS.md)

> **Goal**: Show minimal optional hooks without coupling core.

## Airflow 3 Notes

- Airflow 3 requires Python 3.9+ and is the only supported Airflow target here.
- Airflow 3 replaces `airflow webserver` with `airflow api-server`.
- DAG authoring uses `airflow.sdk.DAG` and `airflow.providers.standard` operators.
- Airflow 3 requires a `dag-processor` service alongside the scheduler.

Key takeaways:

- Hooks are optional and adapter-owned.
- They must not leak secrets or large payloads.
- They preserve core semantics.

Examples:

| Orchestrator     | Hook                                                                                                            | Notes         |
| ---------------- | --------------------------------------------------------------------------------------------------------------- | ------------- |
| Airflow          | set `task.inlets/outlets` from `inputs/outputs` using `Dataset(f'ds://{name}')`                                 | lineage       |
| Dagster          | map `inputs/outputs` to `AssetIn/AssetOut`; wrap execution with `unwrap_result` and pass `dagster_ctx` override | assets        |
| Prefect          | emit artifacts and raise on `Failure`; keep payloads small and secrets out                                      | observability |
| DolphinScheduler | POST `{DS_URL}/projects/{project_code}/process-definition` with `DS_TOKEN` using PipelineSpec step order        | REST export   |

Notes:

- These are adapter extensions.
- Use them only when the orchestrator provides the feature.
