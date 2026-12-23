---
subject: di-effect:guides:data-platform:adapters
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Orchestration Adapters

`di-effect-orchestration` turns one `PipelineSpec` into artifacts for Airflow, Dagster, Prefect and
DolphinScheduler. It compiles the spec once into a compiled source, and each adapter projects that
source. The contract and its reasons are in
[DR-0035](../../decisions/dr-0035-orchestration-adapter-contract.md); this page describes the code.

The repository has no local stack for any of the four orchestrators. Every adapter is tested with
unit tests; no test runs an exported pipeline in a real orchestrator.
[DR-0050](../../decisions/dr-0050-data-platform-companion-services.md) keeps the adapters and says
that a stack returns only together with such a proof.

---

## Compilation

`compile_orchestration_source(spec, context, ...)` in `di_effect_orchestration.runtime.compilation`
returns a `CompiledOrchestrationSource`: a `CompiledOrchestrationPlan` plus the callable of each
task. The arguments after `context` are `registry`, `defaults`, `strict` (default `None`, which
reads the registry's declared `strict`, `false` in the packaged registry), `profile` (default
`base`) and `policy_engine`. `context` is an `AdapterContext` or `None`.

Compilation does this:

- It validates the spec. An error raises `ValueError`. A warning is kept on the plan in `issues`;
  with `strict=True`, or a registry that declares `strict = true`, a warning is an error and raises
  too.
- It takes `order`, `edges` and `roots` from the spec's graph projection.
- It resolves each step's metadata: `defaults`, then pipeline metadata, then step metadata, key by
  key, and applies the conflict rules in the [Appendix](appendix.md). A lower-bound rule reports an
  issue only when it lowers `backfill.max_runs` to `resource.concurrency`, or `sla.max_duration_s`
  to the step's `timeout_s`.
- It classifies the trigger (see below) and builds the context payload: `run_id`, `task_id`,
  `schedule_time`, `attempt`, `upstream_tasks` and `run_key`.
- It builds the governance payload from `owner` (or `catalog.owner`), `ownership.team`,
  `ownership.contact`, `audit.sink`, `release.version`, the pipeline tags and the mode.
- It compiles the provider policies of every task and of the pipeline (see the mapping table).
- It emits the pipeline IR; a failure raises `RuntimeError("IR emission failed")`.

Each `CompiledOrchestrationTask` carries `name`, `callable` (a `module.qualname` reference),
`inputs`, `outputs`, `upstream_tasks`, `downstream_tasks`, `retries`, `timeout_s`, `tags`, the
resolved `metadata`, `provider_policies`, `run_context`, `io_kind` and the asset bindings of its
inputs and outputs. `io_kind` is `source` when the metadata has `source.type`, `sink` when it has
`sink.type`, and `compute` otherwise.

| Layer                         | Owner                                         | Responsibility                               |
| ----------------------------- | --------------------------------------------- | -------------------------------------------- |
| `PipelineSpec`                | `di-effect-data`                              | topology and metadata of the pipeline        |
| `CompiledOrchestrationSource` | `di_effect_orchestration.runtime.compilation` | everything the adapters share, compiled once |
| Provider projection           | `di_effect_orchestration.platforms`           | one adapter per orchestrator                 |

---

## Triggers

A cron trigger is `PipelineSpec.schedule`. An event trigger is declared in the pipeline metadata.
The compiled trigger has one of three kinds:

| Kind       | Condition                 | Fields taken from the metadata                                                                 |
| ---------- | ------------------------- | ---------------------------------------------------------------------------------------------- |
| `event`    | `trigger.type` is `event` | `trigger.source`, `trigger.event`, `partition.*`, `backfill.*`, and `event.id` for the run key |
| `schedule` | the spec has a `schedule` | `partition.key`, `partition.granularity`, `partition.timezone`, `backfill.window`              |
| `manual`   | neither                   | none                                                                                           |

The run key of an event trigger comes from `event.id`, joined with `event.partition` when that is
set, and from nothing else: without `event.id` the trigger has no run key. The context payload's
`run_id` is the run key when there is one; otherwise it is the context's `run_id`, then the
metadata's `run.id`. The Dagster sensor uses the event id of its own context when it has one, and
otherwise passes the compiled run key as it is.

---

## Adapters

Every adapter has `manifest()` and `export(source, export_format=None)`. `export` accepts only a
`CompiledOrchestrationSource` and raises `TypeError` for anything else; an unknown format raises
`ValueError`. The default format of every adapter is `dict`, which needs no orchestrator SDK.

| Adapter                   | Formats                                      | What the non-`dict` formats return                                                                                                                                              |
| ------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `AirflowAdapter`          | `dict`, `dag`                                | `dag`: an `airflow.sdk.DAG` with one `PythonOperator` per task, assets as inlets and outlets, and an asset schedule when the event trigger's source is `dataset`                |
| `DagsterAdapter`          | `dict`, `job`, `definitions`                 | `job`: a job with one op per task; `definitions`: the job plus a schedule when the spec has one and a sensor for an event trigger                                               |
| `PrefectAdapter`          | `dict`, `flow`, `deployment`, `registration` | `flow`: a flow with one task per step; `deployment`: a mapping with schedule, work pool, limits, tags and trigger; `registration`: that mapping wrapped for a deployment client |
| `DolphinSchedulerAdapter` | `dict`, `payload`, `definition`              | `definition`: a workflow definition of shell tasks; `payload`: the definition with the request data for the server, which needs `base_url` and `project_code`                   |

What a projected task runs differs by adapter:

- Airflow calls the step's callable from the `PythonOperator`.
- Dagster and Prefect call the callable of a `compute` task with the results of the tasks that
  produce its inputs. For a `source` or `sink` task they return a mapping that names the task and
  its inputs; they do not read or write.
- DolphinScheduler runs a shell command for each task:
  `di-effect orchestration task invoke --task <name> --callable <reference> --io-kind <kind> --inputs-json <list>`.
  The command imports the callable and calls it with the listed inputs. The callable must be
  importable; a function defined inside another function is refused.

The `dag`, `job`, `definitions` and `flow` formats import the orchestrator's SDK and raise
`DependencyError` when it is missing. Install it with the extra of the same name:
`di-effect-orchestration[airflow]`, `[dagster]`, `[prefect]`, `[dolphinscheduler]`.

`build_projection_bundle(source, adapters=..., export_formats=...)` projects one source through
several adapters and returns an `OrchestrationProjectionBundle`:

```python
from di_effect_core.markers.injection import Param
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.runtime.context import AdapterContext
from di_effect_orchestration.contracts.assertions import assert_export_deterministic
from di_effect_orchestration.contracts.assertions import assert_manifest
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.platforms.prefect import PrefectAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.projection_bundle import build_projection_bundle


@step(outputs=("raw",))
def extract() -> list[dict[str, object]]:
    return [{"order_id": 1}]


@step(inputs=("raw",))
def count(rows: Param[list[dict[str, object]]]) -> int:
    return len(rows)


spec = pipeline("orders_etl").steps(extract, count).schedule("0 2 * * *").build()
context = AdapterContext(run_id="run-1", schedule_time="2026-01-01T02:00:00Z")
compiled = compile_orchestration_source(spec, context)
assert compiled.plan.order == ("extract", "count")
assert compiled.plan.trigger.kind == "schedule"

bundle = build_projection_bundle(
    compiled,
    adapters={
        "airflow": AirflowAdapter(),
        "prefect": PrefectAdapter(),
    },
    export_formats={
        "prefect": "deployment",
    },
)

airflow_payload = bundle.projection("airflow")
prefect_deployment = bundle.projection("prefect")
assert prefect_deployment["schedule"] == "0 2 * * *"

manifest = assert_manifest(AirflowAdapter(), require_formats=("dict", "dag"))
assert_export_deterministic(AirflowAdapter(), compiled)
```

Each platform module also has a bundle helper of its own (`build_airflow_projection_bundle`,
`build_dagster_projection_bundle`, `build_prefect_projection_bundle`,
`build_dolphinscheduler_projection_bundle`).

The capability names a manifest may list are `export`, `policy.mapping`, `runtime.context`,
`assets`, `export.format.dag`, `export.format.payload` and `export.format.definition`.

---

## Policy Mapping

The provider registry (`di_effect_orchestration.runtime.providers.registry`) holds, for each
orchestrator, its package requirement, its export formats, its capabilities and the bindings from
metadata keys to provider policy names. A task or a plan returns its compiled facet with
`provider_policy(provider)`.

| Metadata key           | Airflow      | Dagster                  | Prefect             | DolphinScheduler |
| ---------------------- | ------------ | ------------------------ | ------------------- | ---------------- |
| `resource.queue`       | `pool`       | run tag `resource.queue` | `work_pool`         | `worker_group`   |
| `resource.concurrency` | `pool_slots` | `max_concurrency`        | `concurrency_limit` | `max_running`    |
| `sla.max_duration_s`   | `sla_s`      | `sla_s`                  | `timeout_s`         | `timeout_s`      |
| `backfill.max_runs`    | not bound    | `max_concurrency`        | `concurrency_limit` | `max_running`    |
| `release.version`      | not bound    | run tag                  | not bound           | not bound        |
| `resource.cpu`         | `cpu`        | not bound                | not bound           | not bound        |
| `resource.memory_mb`   | `memory_mb`  | not bound                | not bound           | not bound        |

`backfill.max_runs` is used only when `resource.concurrency` is absent. The Airflow DAG builder
applies `pool` and `pool_slots`, passes `retries`, and sets the execution timeout from `timeout_s`
or, when that is unset, from `sla_s`.

The context an adapter receives is normalized into five fields:

| Field            | Purpose               |
| ---------------- | --------------------- |
| `run_id`         | run correlation       |
| `task_id`        | task identity         |
| `schedule_time`  | logical schedule time |
| `attempt`        | retry count, from 1   |
| `upstream_tasks` | dependency context    |

---

## Acceptance Checklist

The acceptance conditions of [DR-0034](../../decisions/dr-0034-pipeline-dsl-specification.md) and
DR-0035 are checked by the unit tests under `tests/unit/di_effect_orchestration/`. Run them with
`uv run nox -s tests-3.14 -- tests/unit/di_effect_orchestration`.

| Condition                     | Where it is checked                                                                                     |
| ----------------------------- | ------------------------------------------------------------------------------------------------------- |
| Deterministic export          | `assert_export_deterministic`, used in `test_adapter_contracts.py`                                      |
| Export order follows the plan | `test_*_adapter_order_matches_io_execution` in the Airflow, Dagster, Prefect and DolphinScheduler tests |
| Adapter parity                | `test_*_adapter_export_parity` in the Airflow, Dagster and Prefect tests                                |
| Runtime context               | `test_export_payloads.py`, `test_adapters.py`                                                           |
| Conflict rules                | `test_airflow_adapter_conflict_bounds_adjusts_metadata`                                                 |
| Unknown export format         | `assert_export_format_errors`                                                                           |
| Compiled plan integrity       | `test_compiled_source_models.py`                                                                        |

---

## Related Helpers

Database, cache, storage and broker clients live in `di-effect-adapters`, the Kafka and RabbitMQ
clients in `di_effect_adapters.messaging` (`create_kafka_consumer`, `create_kafka_producer`,
`create_rabbitmq_connection`); see [Connectors](connectors/README.md) and
[Ecosystem Integration Mechanisms](ecosystem-integration-mechanisms.md).
