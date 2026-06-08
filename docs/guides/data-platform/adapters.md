# Data Platform - Orchestration Adapters

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-04-19
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Section Index

This document is split into focused sections:

- [Contents](#contents)
- [Triggers and Events](#triggers-and-events)
- [Adapter Contract and Mapping](#adapter-contract-and-mapping)
- [Canonical Compilation Plan](#canonical-compilation-plan)
- [Local Run Parity](#local-run-parity)
- [Optional Adapter Hooks - Airflow/Dagster/Prefect/DolphinScheduler][guide-optional-adapter-hooks-airflowdagsterprefectdolphinscheduler]
- [Pipeline Validation - Optional](#pipeline-validation---optional)
- [Extension Packaging - Proposed](#extension-packaging---proposed)
- [Adapter Test Matrix - Minimal](#adapter-test-matrix---minimal)

For cross-links and navigation, use the section index above.

---

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)
- [Triggers and Events](#triggers-and-events)
- [Adapter Contract and Mapping](#adapter-contract-and-mapping)
- [Canonical Compilation Plan](#canonical-compilation-plan)
- [Local Run Parity](#local-run-parity)
- [Optional Adapter Hooks - Airflow/Dagster/Prefect/DolphinScheduler][guide-optional-adapter-hooks-airflowdagsterprefectdolphinscheduler]
- [Pipeline Validation - Optional](#pipeline-validation---optional)
- [Extension Packaging - Proposed](#extension-packaging---proposed)
- [Adapter Test Matrix - Minimal](#adapter-test-matrix---minimal)

---

## Triggers and Events

- **Status**: Active
- **Last Updated**: 2026-04-19
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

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

---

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
from typing import Mapping, Protocol, Sequence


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

---

## Adapter Contract and Mapping

- **Status**: Active
- **Last Updated**: 2026-04-19
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

Adapters project compiled orchestration sources into orchestrator-native artifacts and enforce
policy mappings without altering core semantics.

Key takeaways:

- `export` is deterministic over one compiled source.
- Unknown metadata keys are preserved, not discarded.
- Context normalization is adapter-owned.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Policy DSL - Metadata
  Keys.

```python
from importlib import import_module
from typing import Any, Dict

from di_effect_core.injector.variants.core import Injector
from di_effect_data.runtime.context import unwrap_result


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

- Validation and metadata-default application happen during compilation, not on the provider
  adapter.
- `export` must be deterministic and preserve the canonical graph projection: `order`, `edges`, and
  `roots`.
- Unknown keys are preserved.
- Adapters may offer optional helpers (`build`, `normalize_context`).

---

## Canonical Compilation Plan

- **Status**: Active
- **Last Updated**: 2026-04-21
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

All external orchestrator exports compile through
`di_effect_orchestration.runtime.compilation.compile_orchestration_plan()` before any provider SDK
surface is touched.

When one business pipeline must project into more than one external control plane, use
`compile_orchestration_source()` once and hand the resulting compiled source to one adapter, or pass
that compiled source to `build_projection_bundle()` when the same pipeline must materialize multiple
provider projections in one call. That keeps trigger normalization, governance payloads, topology,
and runtime context fixed before provider projection begins.

The canonical compiled runtime surface is public and singular:

- `CompiledOrchestrationPlan`
- `CompiledOrchestrationTask`
- `CompiledOrchestrationTrigger`
- `CompiledAssetBinding`
- `CompiledOrchestrationSource`

The compiled plan is the single adapter-facing owner for:

- deterministic `order`, `edges`, and `roots`
- trigger classification (`manual`, `schedule`, `event`) and run-key normalization
- governance payloads (`audit.*`, `ownership.*`, release tags, pipeline mode)
- lineage or asset bindings for logical inputs and outputs
- normalized adapter context plus effective pipeline or step run context
- compiled provider-policy facets for Airflow, Dagster, Prefect, and DolphinScheduler
- resolved task metadata, upstream/downstream task topology, and IR artifacts

Projection responsibilities stay narrow:

| Layer                       | Owner                                         | Responsibility                                                                                                                                         |
| --------------------------- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `PipelineSpec`              | `di-effect-data`                              | Immutable semantic source for pipeline topology and metadata                                                                                           |
| `CompiledOrchestrationPlan` | `di-effect-orchestration.runtime.compilation` | Compile shared adapter-facing semantics once                                                                                                           |
| Provider projection         | `di_effect_orchestration.platforms.*`         | Map the compiled plan into Airflow DAGs, Dagster jobs or `Definitions`, Prefect flows or deployments, and DolphinScheduler definitions or API payloads |
| Durable runtime             | `di_effect_orchestration.workers`             | Own repo-kernel durable execution; not replaced by external orchestrators                                                                              |

Rules:

- Tool surfaces must not build provider-native graphs directly from `PipelineSpec` when a canonical
  adapter projection already exists.
- Tool entrypoints should explicitly call `compile_orchestration_source()` before
  `adapter.export(...)`. Platform adapters are projection-only and expect a
  `CompiledOrchestrationSource`; use `build_projection_bundle()` when one entrypoint materializes
  multiple provider projections from the same compiled source.
- Metadata defaults are compile-time inputs. Apply them in
  `compile_orchestration_source(..., defaults=...)` rather than storing them on the provider adapter
  projection surface.
- Dict exports stay deterministic and available without optional provider SDKs so contract tests can
  validate semantics even when Airflow, Dagster, Prefect, or DolphinScheduler are not installed.
- Provider policy defaults and overrides compile once into the plan or task models. Native provider
  builders should consume `plan.provider_policy(...)` and `task.provider_policy(...)`; provider dict
  exports should consume the runtime helper that projects those compiled facets.
- Provider facts are registry-owned. `runtime.providers.registry` owns ids, supported versions,
  package requirements, images, capabilities, export formats, and metadata-to-policy bindings;
  `runtime.providers.model`, `runtime.providers.projection`, and `runtime.providers.dependencies`
  expose derived model, manifest/format, and optional dependency seams. Platform adapters should not
  carry parallel manifest facts, optional dependency handles, or custom format validators.
- Provider-native richness belongs after compilation, not before it. Airflow can add pool or asset
  schedule bindings, Dagster can add job or `Definitions` objects, Prefect can add flow or
  deployment payloads, and DolphinScheduler can add process-definition or API wrapper payloads.
- Provider-native object or definition builders should consume `CompiledOrchestrationPlan` and
  `CompiledOrchestrationTask` directly. Generic export-payload assembly is a separate
  adapter-internal serialization path, not the semantic owner for native provider objects.
- `build_export_payload()` is an adapter-internal primitive. External callers should use
  `compile_orchestration_source()`, `build_projection_bundle()`, or a concrete platform adapter
  rather than assembling export payloads directly.

```python
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.platforms.prefect import PrefectAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.projection_bundle import build_projection_bundle

compiled = compile_orchestration_source(spec, context)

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
```

---

## Adapter Manifest (Capability Declaration)

Adapters expose `manifest()` returning `AdapterManifest` with capabilities and export formats. Use
the contract helpers for deterministic checks.

```python
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.contracts.assertions import assert_manifest
from di_effect_orchestration.platforms.airflow import AirflowAdapter

adapter = AirflowAdapter()
manifest: AdapterManifest = adapter.manifest()
assert_manifest(adapter)
```

**Capability keys** (non-exhaustive): `export`, `policy.mapping`, `runtime.context`,
`export.format.dag`, `export.format.payload`, `export.format.definition`, `assets`.

---

## IR-First Adapter Track (Planned)

IR-first adapters consume Pipeline IR and Query IR artifacts from CAS to drive execution. Use a
dual-path compatibility window: baseline runner and IR-first adapter both execute, parity tests
compare outputs, and rollback remains available until governance gates pass.

Architecture guide:

- [Data Platform - IR Execution Architecture](ir-execution-architecture.md)

### Orchestrator Mapping - Projection + Runtime + Policy

The native graph column is intentionally omitted: once compilation finishes, topology already lives
in the shared `OrchestrationPlan`. DAGs, jobs, flows, deployments, and process definitions are
projection envelopes, not semantic graph authors.

| Orchestrator     | Projection Artifact                          | Adapter-Owned Task Envelope                           | Normalized Context                   | Policy Mapping                                    |
| ---------------- | -------------------------------------------- | ----------------------------------------------------- | ------------------------------------ | ------------------------------------------------- |
| Airflow          | DAG projected from compiled plan             | Python callable wrapper over compiled step payload    | `context` dict -> DI overrides       | retries, SLA, schedule, pools                     |
| Dagster          | job / `Definitions` projected from plan      | `op`/asset wrapper over compiled step payload         | `AssetExecutionContext` / op context | assets from `inputs/outputs`, retries, partitions |
| Prefect          | flow / deployment projected from plan        | task wrapper over compiled step payload               | `task_run`/`flow_run`                | retries, timeouts, tags, concurrency              |
| DolphinScheduler | definition / API payload projected from plan | Python or SDK task wrapper over compiled step payload | task instance context                | retries, timeouts, queues                         |

### Execution Kernel and Runner

```python
from typing import Any, Dict

from attrs import frozen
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

- CLI example: expose package-owned runners through `di-effect` before documenting operator
  invocation; do not publish direct module entrypoints such as `pipeline_runner`.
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

---

## Local Run Parity

- **Status**: Active
- **Last Updated**: 2026-04-19
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

> **Goal**: Execute the same PipelineSpec locally with deterministic semantics.

Key takeaways:

- The same spec runs locally and in orchestration.
- Execution order is deterministic via `validate_spec`.
- Overrides inject test data without changing the graph.
- Canonical PipelineSpec and AdapterContext examples live in
  [Canonical Examples](appendix.md#canonical-examples).

---

## Acceptance Gates - Executable Checklist

Notes:

- Test names below are illustrative; keep one canonical name per gate in extension CI.
- Record evidence in CI artifacts (logs + fixtures + export snapshots).
- Use [RUN-10](../reference/runbook-registry.md) with `--pytest-args -k <check>` for the examples
  below.

| Gate                          | Evidence                                       | Minimal check (keyword)                     |
| ----------------------------- | ---------------------------------------------- | ------------------------------------------- |
| Spec determinism              | Stable step/edge order across runs             | `pipeline_determinism`                      |
| Export ordering               | Stable export identifiers + ordering           | `export_ordering`                           |
| Adapter parity                | Local Injector vs adapter export equivalence   | `adapter_parity`                            |
| Runtime context normalization | Canonical run_id/task_id/schedule_time/attempt | `runtime_context_normalization`             |
| Conflict rules                | Known conflicts resolved deterministically     | `policy_conflict_resolution`                |
| Metadata schema lint          | CI strict validation passes                    | [SSOT-11](../reference/runbook-registry.md) |

---

## Integration Acceptance (Minimum)

> **Goal**: Validate non-orchestrator integrations with lightweight evidence.

| Capability        | Evidence artifact                 | Verification signal    |
| ----------------- | --------------------------------- | ---------------------- |
| Lineage           | lineage export snapshot           | graph renders          |
| Catalog/data map  | catalog ingest report             | dataset searchable     |
| BI/semantic layer | BI model snapshot + access policy | dashboard connects     |
| Data quality      | quality report + thresholds       | `quality.pass` signal  |
| API/sharing       | API contract + audit logs         | audit sink receives    |
| Source resilience | failover audit events + staleness | freshness within bound |

Notes:

- Use
  [Integration Acceptance Checklist
  (Minimum)][guide-appendix-integration-acceptance-checklist-minimum]
  as the acceptance checklist.
- Integration landing guidance is in
  [Ecosystem Integration Mechanisms](ecosystem-integration-mechanisms.md).
- Source resilience evidence is required only when `source.candidates` is configured.

---

## Integration Adapter Test Matrix (Minimum)

> **Goal**: Map adapter tests to acceptance evidence with minimal coverage.

| Capability        | Test focus                   | CI check (keyword) | Evidence artifact       | Gate |
| ----------------- | ---------------------------- | ------------------ | ----------------------- | ---- |
| Lineage           | export + event schema        | `lineage_export`   | lineage export snapshot | P1   |
| Catalog/data map  | ingest + ownership fields    | `catalog_ingest`   | ingest report           | P1   |
| BI/semantic layer | BI metadata + access tags    | `bi_metadata`      | BI model snapshot       | P2   |
| Data quality      | check execution + thresholds | `quality_checks`   | quality report          | P1   |
| API/sharing       | audit events + SLA fields    | `api_audit`        | audit log extract       | P1   |

Notes:

- Gates are minimal; tighten to org policy under the relevant scope.
- Keep artifacts deterministic and stored in CI evidence.

---

## CI Evidence Template

Template (store one artifact per gate run):

```text
gate: adapter_parity
spec: orders_etl
adapter: dagster
commit: <sha>
artifacts:
  - logs/adapter_parity.log
  - exports/orders_etl/dagster/export.json
  - comparisons/orders_etl/dagster_vs_local.json
result: pass
```

Notes:

- Keep export snapshots deterministic and versioned.
- Include a comparison summary (counts + ordering diff) in CI artifacts.

```python
from typing import Dict, List, Set
from graphlib import CycleError, TopologicalSorter

from di_effect_data.pipeline.spec.core import PipelineSpec

try:
    import networkx as nx
except ImportError:
    nx = None


def validate_spec(spec: PipelineSpec) -> List[str]:
    if nx is not None:
        graph = nx.DiGraph()
        graph.add_nodes_from([s.name for s in spec.steps])
        graph.add_edges_from(spec.edges)
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("Pipeline graph contains a cycle")
        return list(nx.topological_sort(graph))

    deps: Dict[str, Set[str]] = {s.name: set() for s in spec.steps}
    for src, dst in spec.edges:
        deps.setdefault(dst, set()).add(src)
        deps.setdefault(src, set())
    try:
        return list(TopologicalSorter(deps).static_order())
    except CycleError:
        raise ValueError("Pipeline graph contains a cycle")
```

Notes:

- `validate_spec` defines deterministic execution order.
- DI dependencies still resolve inside each step.
- Result objects are returned for full error visibility.
- Data movement is external; inject data via overrides for local tests.

---

## Optional Adapter Hooks - Airflow/Dagster/Prefect/DolphinScheduler

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

> **Goal**: Show minimal optional hooks without coupling core.

---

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

---

## Pipeline Validation - Optional

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

> **Goal**: Validate DAG integrity before export.

Key takeaways:

- Validation stays in the extension layer.
- Topological order is reused for local runs.
- Errors are deterministic and explicit.

```python
pipeline_meta = {
    "catalog.name": "orders_core",
    "catalog.owner": "data-platform",
    "catalog.tier": "gold",
    "ownership.team": "data-platform",
    "ownership.contact": "#oncall-data",
    "audit.sink": "openlineage",
    "lineage.emit": True,
    "quality.profile": "standard",
    "trigger.type": "event",
    "trigger.source": "dataset",
    "trigger.event": "ds://orders_raw",
    "obs.freshness_sla_s": 7200,
    "backfill.window": "2024-01-01/2024-01-31",
    "backfill.event_window": "PT6H",
    "backfill.max_runs": 24,
    "backfill.dedup_key": "event_id",
    "backfill.late_policy": "quarantine",
    "partition.key": "ds",
    "partition.granularity": "day",
    "partition.strategy": "time",
    "partition.timezone": "UTC",
    "governance.classification": "pii",
    "governance.region": "cn-hk",
    "lifecycle.retention_days": 90,
    "lifecycle.archive_uri": "s3://archive/orders",
    "release.version": "2.1.0",
    "sla.max_duration_s": 3600,
}

from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_adapters.database.sql.keys import SQL_PARAMS

step_meta = {
    "quality.checks": ["row_count", "schema"],
    "quality.severity": "fail",
    "checkpoint.key": "orders:extract",
    "checkpoint.store.type": "redis",
    "checkpoint.store.uri": "redis://checkpoint:6379/0",
    "checkpoint.interval": 1000,
    "resource.uri": "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
    SQL_DIALECT: "postgres",
    SQL_MODE: "extract",
    SQL_PARAMS: {"ds": "2024-01-01"},
    "source.type": "rdbms",
    "source.table": "orders",
    "sink.type": "file",
    "sink.path": "var/data/examples/orders_snapshot.parquet",
    "sink.format": "parquet",
    "cache.enabled": True,
    "cache.key": "orders:transform:2024-01-01",
    "cache.store": "redis",
    "cache.ttl_s": 3600,
    "obs.volume.min": 1000,
    "obs.volume.max": 1000000,
    "obs.drift.method": "psi",
    "obs.drift.threshold": 0.2,
    "resource.cpu": 2.0,
    "resource.memory_mb": 4096,
    "resource.queue": "etl-heavy",
    "resource.concurrency": 8,
    "schema.name": "orders_v2",
    "schema.version": "2.1.0",
    "schema.compatibility": "backward",
    "schema.format": "arrow",
    "schema.registry": "datahub",
    "governance.redact_keys": ["ssn", "email"],
}
```

For DolphinDB-specific metadata, use a dedicated step payload:

```python
ddb_step_meta = {
    "resource.uri": "res://di-effect/examples/ddb/examples/orders/derive_orders@v1",
    DDB_DATABASE: "dfs://dwd",
    DDB_TARGET_TABLE: "orders_detail",
    DDB_PARAMS: {"src_table": "orders"},
}
```

Notes:

- Keep validation in the extension layer, not core.
- Use the returned order for local execution.
- Place `validate_spec` in a shared module (for example `di_effect_data.validation`).

---

## Extension Packaging - Proposed

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

Key takeaways:

- Core packages remain small.
- Adapters and integrations are separate releases.
- Compatibility matrices document supported versions.

Packaging map:

| Area               | Packages                                                                                                                                  | Notes        |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------ |
| Core               | `di-effect-data`, `di-effect-orchestration`                                                                                               | core runtime |
| Orchestrators      | `di-effect-orchestration` modules: airflow, dagster, prefect, dolphinscheduler                                                            | adapters     |
| Compute/data       | `di-effect-data` (Pandas/Polars/Arrow IO + lakehouse helpers + Dask/Ray distributed bindings); `di-effect-orchestration` (Kafka/RabbitMQ) | compute      |
| Storage/connectors | `di-effect-adapters` (PostgreSQL/MySQL/MSSQL/DolphinDB/Redis/DuckDB/S3/OSS/Blob); `di-effect-orchestration` (Kafka/RabbitMQ)              | connectors   |
| Quality/metadata   | `di-effect-governance` (catalog/lineage); `di-effect-data` (quality/transforms/runtime IO)                                                | governance   |
| Govern/ops         | `di-effect-observability`, `di-effect-governance`, `di-effect-orchestration`, `di-effect-ai` (optional)                                   | ops          |

Example (connector helpers):

```python
from di_effect_adapters.cache.redis import create_redis_client
from di_effect_adapters.database.backends.postgres import create_postgres_connection
from di_effect_orchestration.stream.kafka import create_kafka_consumer

pg = create_postgres_connection(
    "postgres://admin:__SET_ME__@localhost/db", connect_timeout=3
)
cache = create_redis_client(url="redis://localhost:6379/0")
consumer = create_kafka_consumer(["events"], bootstrap_servers="localhost:9092")
```

Notes:

- Keep adapters optional and versioned independently (ADR-020).
- Publish a compatibility matrix in core docs.
- Redis connector targets the Redis protocol; Redis-compatible engines (for example, Dragonfly) are
  supported when used as drop-in replacements and metadata still uses `redis`.
- The ecosystem plan treats io/sql/quality/catalog/lineage/sla/backfill/resource as future
  verticals.
- Until a surface area justifies a package, keep them as modules inside `di-effect-data`,
  `di-effect-governance`, or `di-effect-orchestration` (see
  [Ecosystem Plan (Monorepo + Extensions)][planning-eco-001-ecosystem-plan]).

---

## Adapter Test Matrix - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Data Platform - Orchestration Adapters](#data-platform---orchestration-adapters)

Key takeaways:

- Parity and determinism are non-negotiable.
- Policy mapping must be verifiable.
- Data/quality/governance checks are first-class.

| Area           | Goal                                                                  | Applies             | Notes                                                  |
| -------------- | --------------------------------------------------------------------- | ------------------- | ------------------------------------------------------ |
| Graph/Parity   | determinism, local parity                                             | all                 | topological order, fixture outputs                     |
| Context/Policy | context binding, policy semantics                                     | all + CI            | override keys, trigger/backfill rules                  |
| Reliability    | retry mapping, failure mapping                                        | all                 | Failure raises                                         |
| Resources      | parallel fan-out, resource mapping, SLA mapping                       | orchestrators       | no cross-step races, pool/queue match, breach triggers |
| Data           | quality gating, schema validation, lineage export, observability SLIs | adapters            | edge count match, freshness/volume                     |
| Connectors     | SQL/DDB execution, source/sink parity                                 | IO/SQL/DDB          | rows/counts, keys resolved                             |
| Governance     | redaction                                                             | governance adapters | no sensitive logs                                      |

---

## Integration Test Samples (Minimal)

> **Goal**: Offer concrete test examples for non-orchestrator integrations.

| Capability        | Test name (example)             | Assertion focus              | Evidence artifact    | Tier gate   |
| ----------------- | ------------------------------- | ---------------------------- | -------------------- | ----------- |
| Streaming         | `test_stream_checkpoint_resume` | checkpoint resume + lag emit | checkpoint snapshot  | Gold/Silver |
| Feature store/ML  | `test_feature_pit_snapshot`     | PIT join correctness         | PIT dataset snapshot | Gold        |
| BI/semantic layer | `test_bi_model_metadata`        | `bi.*` + catalog alignment   | BI model snapshot    | Gold/Silver |
| Data APIs/sharing | `test_api_audit_events`         | audit events + SLA fields    | audit log extract    | Gold/Silver |

Notes:

- These tests validate the adapter layer only; engines remain external.
- Store evidence snapshots in CI artifacts.
- Tier gates align with
  [Tier-to-Threshold Matrix (Minimal)](appendix.md#tier-to-threshold-matrix-minimal).

[guide-appendix-integration-acceptance-checklist-minimum]: appendix.md#integration-acceptance-checklist-minimum
[guide-optional-adapter-hooks-airflowdagsterprefectdolphinscheduler]: #optional-adapter-hooks---airflowdagsterprefectdolphinscheduler
[planning-eco-001-ecosystem-plan]: ../../planning/archive/eco-001-ecosystem-plan.md
