# Triggers and Events

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Orchestration Adapters](../03_ADAPTERS.md)

> **Goal**: Unify time-based schedules and event-driven triggers without changing core semantics.

Key takeaways:

- Time triggers live in `schedule`; event triggers live in `trigger.*`.
- Adapters own event detection and run-key generation.
- Determinism is preserved by keeping schedule semantics explicit.
- Adapters compile into the same Spec -> Plan -> Run substrate; no new runtime semantics.

Time triggers use `PipelineSpec.schedule`. Event triggers are declared in `PipelineSpec.metadata`
under `trigger.*` and mapped by adapters.

```python
from typing import Optional


def event_run_key(event_id: str, partition: Optional[str] = None) -> str:
    return f"{event_id}:{partition}" if partition else event_id
```

Notes:

- `type` values: `schedule`, `event`, `manual`.
- `source` identifies the event system (dataset, kafka, http).
- Keep `schedule` for cron-like triggers to preserve determinism.
- Adapters map events to datasets, sensors, or automations.

## Event Trigger Mapping - Adapters

| Orchestrator     | Native Construct   | Mapping                                                                                              | Run Key         |
| ---------------- | ------------------ | ---------------------------------------------------------------------------------------------------- | --------------- |
| Airflow          | Dataset schedule   | If `trigger.type=event` and `trigger.source=dataset`, set DAG schedule to `[Dataset(trigger.event)]` | n/a             |
| Dagster          | Sensor             | Sensor emits `RunRequest` when event is available; tag `trigger.event`                               | `event_run_key` |
| Prefect          | Automation + event | Automation matches `trigger.event` and runs deployment                                               | `event_run_key` |
| DolphinScheduler | Workflow trigger   | REST or SDK `start_process_instance` with `trigger.event`                                            | n/a             |

### Event API Examples - Prefect, DolphinScheduler

| System           | Action            | Example Endpoint                                                                                    | Auth                     | Payload Keys                                                                                                                                                       |
| ---------------- | ----------------- | --------------------------------------------------------------------------------------------------- | ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Prefect          | Create automation | `POST {PREFECT_API_URL}/automations` (if base includes `/api`)                                      | Bearer `PREFECT_API_KEY` | `name`, `enabled`, `description`; `trigger:{type:event,match:{event},within}`; `actions:[{type:run-deployment,deployment_id,parameters:{'trigger.event': event}}]` |
| Prefect          | Emit event        | `POST {PREFECT_API_URL}/events` (if base includes `/api`)                                           | Bearer `PREFECT_API_KEY` | `event`, `resource:{id,name}`, `related:[]`, `payload:{source}`, `occurred`                                                                                        |
| Prefect          | Create flow run   | `POST {PREFECT_API_URL}/deployments/{deployment_id}/create_flow_run` (if base includes `/api`)      | n/a                      | `parameters:{'trigger.event': event_id}`                                                                                                                           |
| Prefect          | SDK flow run      | `client.create_flow_run_from_deployment(deployment_id=deployment_id, parameters=params, tags=tags)` | SDK                      | `deployment_id`, `parameters`, `tags`                                                                                                                              |
| DolphinScheduler | Start process     | `POST {DS_URL}/projects/{project_code}/executors/start-process-instance`                            | header `token: DS_TOKEN` | `processDefinitionCode`, `startParams` (`trigger.event=event_id` or JSON by version)                                                                               |

### Event Payload Contract

| Field             | Type | Purpose                 | Notes                            |
| ----------------- | ---- | ----------------------- | -------------------------------- |
| `event.id`        | str  | Unique event identifier | Used for dedup and run keys      |
| `event.time`      | str  | Event time (ISO-8601)   | Used for `backfill.event_window` |
| `event.source`    | str  | Source system           | Matches `trigger.source`         |
| `event.partition` | str  | Partition value         | Maps to `partition.key`          |
| `event.ref`       | str  | Payload reference       | Pointer to blob or log           |

Run key helper:

```python
from typing import Mapping, Sequence

from typing_extensions import Protocol


class SqlExecutor(Protocol):
    def fetch_path(
        self, path: str, params: Mapping[str, object]
    ) -> Sequence[Mapping[str, object]]:
        raise NotImplementedError("SqlExecutor.fetch_path must be implemented")

    def execute_path(self, path: str, params: Mapping[str, object]) -> int:
        raise NotImplementedError("SqlExecutor.execute_path must be implemented")
```

Notes:

- Adapters derive deterministic run keys from `event.id` plus optional partition for event-triggered
  exports.
- Missing fields default to `None`.
- Use `backfill.dedup_key` to derive `event.id` and pass run keys to sensors or automations.
- Prefer dataset triggers when `trigger.source=dataset`.
- Airflow dataset triggers require `outlets`.
- Prefect API paths differ across 2.x/3.x and Cloud/Server; prefer the SDK or confirm whether
  `PREFECT_API_URL` already includes `/api`.
- DolphinScheduler API paths and auth headers are deployment/version-specific; prefer SDK where
  possible.

**Continued**:

- The core remains schedule-agnostic; event detection stays in adapters when native triggers are
  missing.

### Orchestrator Consistency - Core Behaviors

> **Goal**: Keep behavior parity across Airflow, Dagster, Prefect, and DolphinScheduler.

Key takeaways:

- Policy semantics are identical; only mapping differs.
- Retries and timeouts are enforced at task boundaries.

| Behavior    | Airflow             | Dagster         | Prefect             | DolphinScheduler    |
| ----------- | ------------------- | --------------- | ------------------- | ------------------- |
| Schedule    | DAG schedule        | schedule/sensor | deployment schedule | workflow schedule   |
| Retries     | `retries` + delay   | op retry policy | task retry settings | task retry params   |
| Timeout     | `execution_timeout` | op timeout      | task timeout        | task timeout        |
| Concurrency | pool/pool slots     | max concurrency | work pool limits    | worker group limits |
| Tags/labels | DAG/task tags       | run tags        | flow/run tags       | process tags        |

Parity rules:

- `resource.*`, `sla.*`, `backfill.*` must map 1:1 to native fields.
- Adapter exports must preserve `inputs/outputs` and step ordering.
- Retry and timeout defaults are adapter-owned, never implicit in core.
