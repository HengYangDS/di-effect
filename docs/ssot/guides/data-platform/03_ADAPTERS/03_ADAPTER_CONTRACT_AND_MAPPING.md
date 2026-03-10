# Adapter Contract and Mapping

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Orchestration Adapters](../03_ADAPTERS.md)

Adapters compile PipelineSpec into orchestrator-native artifacts and enforce policy mappings without
altering core semantics.

Key takeaways:

- `export` is deterministic; `validate` enforces policy correctness.
- Unknown metadata keys are preserved, not discarded.
- Context normalization is adapter-owned.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Policy DSL - Metadata
  Keys.

```python
from importlib import import_module
from typing import Any, Dict

from di_effect_core.injector.core import Injector
from di_effect_data.runtime import unwrap_result


def run_step(injector: Injector, fn, overrides: Dict[str, Any]) -> object:
    return unwrap_result(injector.run(fn, **overrides))


def run_step_entry(
    module_path: str, pipeline_obj: str, step_name: str, overrides: Dict[str, Any]
) -> object:
    spec = getattr(import_module(module_path), pipeline_obj)
    step = next(s for s in spec.steps if s.name == step_name)
    return run_step(Injector(), step.fn, overrides)
```

Notes:

- `validate` returns errors (strict in CI, warn-only in prod).
- `export` must be deterministic.
- Unknown keys are preserved.
- Adapters may offer optional helpers (`build`, `normalize_context`).

---

## Adapter Manifest (Capability Declaration)

Adapters expose `manifest()` returning `AdapterManifest` with capabilities and export formats. Use
the contract helpers for deterministic checks.

```python
from di_effect_orchestration.adapters import AdapterManifest
from di_effect_orchestration.contracts import assert_manifest
from di_effect_orchestration.airflow import AirflowAdapter

adapter = AirflowAdapter()
manifest: AdapterManifest = adapter.manifest()
assert_manifest(adapter)
```

**Capability keys** (non-exhaustive): `export`, `validate`, `policy.mapping`, `runtime.context`,
`export.format.dag`, `export.format.payload`, `export.format.definition`, `assets`.

---

## IR-First Adapter Track (Planned)

IR-first adapters consume Pipeline IR and Query IR artifacts from CAS to drive execution. Use a
dual-path compatibility window: baseline runner and IR-first adapter both execute, parity tests
compare outputs, and rollback remains available until governance gates pass.

Reference:

- [Data Platform - IR Execution Architecture](../17_IR_EXECUTION_ARCHITECTURE.md)

### Orchestrator Mapping - Graph + Runtime + Policy

| Orchestrator     | Native Graph    | Step Wrapper            | Context                        | Policy Mapping                        |
| ---------------- | --------------- | ----------------------- | ------------------------------ | ------------------------------------- |
| Airflow          | DAG + Operators | PythonOperator/TaskFlow | `context` dict -> DI overrides | retries, SLA, schedule, pools         |
| Dagster          | Assets/Ops      | `op`/`asset`            | `AssetExecutionContext`        | assets from `inputs/outputs`, retries |
| Prefect          | Flow + Task     | `task` + `flow`         | `task_run`/`flow_run`          | retries, timeouts, tags, concurrency  |
| DolphinScheduler | Workflow + Task | Python task (SDK/REST)  | task instance context          | retries, timeouts, queues             |

### Execution Kernel and Runner

```python
from typing import Any, Dict

from di_effect_compat.attrs import frozen
from dynaconf import Dynaconf


@frozen(slots=True)
class AppConfig:
    db_url: str
    retries: int = 2


def load_config() -> AppConfig:
    settings = Dynaconf(settings_files=["settings.toml", ".secrets.toml"])
    data: Dict[str, Any] = settings.as_dict()
    return AppConfig(db_url=data["db"]["url"], retries=int(data.get("retries", 2)))
```

Notes:

- CLI entrypoint example: RUN-80 with module `pipeline_runner` and args
  `mypkg.pipelines etl_pipeline extract`.
- Orchestrators pass runtime context as overrides after normalization.
- DI providers are configured before invoking steps.

### Metadata and Context Mapping

| Field            | Airflow           | Dagster         | Prefect       | DolphinScheduler   |
| ---------------- | ----------------- | --------------- | ------------- | ------------------ |
| `schedule`       | DAG `schedule`    | job schedule    | flow schedule | workflow schedule  |
| `retries`        | task retries      | op retry policy | task retries  | task retries       |
| `timeout_s`      | execution timeout | op timeout      | task timeout  | task timeout       |
| `tags`           | task tags         | asset/op tags   | task tags     | labels/description |
| `ownership.team` | DAG owner         | asset owner     | flow owner    | workflow owner     |

Runtime context normalization targets:

| Field            | Purpose               |
| ---------------- | --------------------- |
| `run_id`         | run correlation       |
| `task_id`        | task identity         |
| `schedule_time`  | logical schedule time |
| `attempt`        | retry count           |
| `upstream_tasks` | dependency context    |

Recommended keys by adapter:

| Adapter          | Keys                                                                   |
| ---------------- | ---------------------------------------------------------------------- |
| Airflow          | `dag_id`, `task_id`, `run_id`, `execution_date`, `try_number`          |
| Dagster          | `run_id`, `job_name`, `op_name`, `partition_key`                       |
| Prefect          | `flow_run_id`, `task_run_id`, `flow_name`, `task_name`                 |
| DolphinScheduler | `process_instance_id`, `task_instance_id`, `process_name`, `task_name` |
