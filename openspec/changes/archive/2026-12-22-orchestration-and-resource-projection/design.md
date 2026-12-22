# Design: Orchestration IR and Resource Projection

## Context

DR-0059 gives the lead orchestrator only when, which partition and which cut. The kit's contract
and IR own the graph; the lake owns partition state, check results and approvals. Step 4 landed the
cut vector `Cut` in `di_effect_data.io.storage.lakehouse.run_manifest`; the time-contract step
landed the late policy reader in `di_effect_data.cdc.late_policy`. The orchestration package
compiles one `PipelineSpec` into a `CompiledOrchestrationSource` that Airflow, Dagster, Prefect and
DolphinScheduler project. Until this Change the compiled plan carried no orchestration IR: the
metadata keys `resource.cpu` and `resource.memory_mb` reached an Airflow policy dict but never a
Pod, the Dagster binding mapped neither, `backfill.max_runs` was the only backfill control, and no
test ran an exported pipeline on an orchestrator.

## Goals / Non-Goals

- Goals: the IR declarations exist once in `di_effect_orchestration.runtime.ir`, are validated, are
  read from metadata by compilation and carried in the compiled plan payload; a `Resource` projects
  to a Kubernetes Pod manifest that carries requests, limits and a service account; backfill is
  bounded by `backfill.budget_core_hours`; one compiled export pipeline runs on the real Dagster
  execution engine.
- Non-Goals: applying the Pod manifest to a Kubernetes cluster, running an Airflow stack or
  scheduler daemon, the orchestrator's recorded cut (step 4's `require_recorded_cut` already
  compares it), identity and OpenMetadata (step 6), and a new DAG language.

## Decisions

- **One IR module, not per-adapter models.** `runtime.ir` holds `Resource`, `LatePolicy`, `Check`,
  `AssetDecl`, `Backfill` and `BackfillPlan`; `Cut` is re-exported from the run manifest module so
  there is one cut type. Each model validates in `__attrs_post_init__` and has a deterministic
  `to_payload()`; the metadata readers live on the declarations (`from_metadata`,
  `from_quality_metadata`) beside the fields they read.
- **Declarations are read at compile time.** `compile_orchestration_plan` reads `Resource`,
  `LatePolicy`, `Check` per task and `AssetDecl`, `Backfill` per plan from the resolved metadata,
  so adapters project the compiled plan and never parse metadata again. Payloads add `resource`,
  `late_policy`, `checks` per task and `assets`, `backfill` per plan.
- **Late policy needs a window only for quarantine.** `LatePolicy` default is `reprocess`; a
  `quarantine` policy without `backfill.late_window` is refused at compile time.
- **A Pod needs an identity.** `build_pod_manifest` sets `serviceAccountName` from the resource and
  refuses a resource without a service account; `priorityClassName` is the declared priority; the
  queue is the `kueue.x-k8s.io/queue-name` LocalQueue label beside `di-effect/queue`; requests
  and limits are both the declared cpu and memory. `engine_memory_mb` defaults to `memory_mb`,
  must be a positive integer not higher and is passed as `DI_EFFECT_ENGINE_MEMORY_MB`. Kubernetes
  quantities: integer cpu as `"2"`, a fraction as millicores rounded up (`"1500m"`, never `"0m"`),
  memory as `"<n>Mi"`; the Pod name, service account and priority are DNS-1123 names and the queue
  is a label value.
- **Budget is core-hours, not concurrency.** `backfill.budget_core_hours` is the budget;
  `backfill.max_runs` stays a concurrency limit and `backfill.order` picks the order. `plan_backfill`
  costs each partition `resource.cpu * estimate_hours` and stops at the first partition that would
  exceed the budget, with a `1e-9` core-hour tolerance for float sums; it and all later partitions
  are deferred, so the plan never overspends. Partitions are compared as text for duplicates.
- **Real orchestrator proof uses Dagster in-process.** Dagster is the repository's installed
  optional provider; `build_dagster_projection_bundle(source, include_job=True).projection("job")`
  builds a real Dagster `JobDefinition`, and `execute_in_process()` runs it on the Dagster engine.
  No scheduler daemon or Kubernetes cluster is started; the Pod manifest is checked structurally.
- **Did not add a second dependency graph or an Argo/Prefect projection.** The Pod shell is a
  projection of the kit's `Resource`, not another adapter.

## Risks / Trade-offs

- The Pod manifest is not applied to a cluster; schema drift in the Kubernetes API would not be
  caught until a cluster run exists. Mitigation: the fields are plain `v1` Pod fields and the
  manifest shape is pinned by tests; a cluster proof stays open.
- The Dagster in-process run is a real execution engine run but not a scheduler run. A deployed
  Dagster or Airflow stack proof stays open.
- `estimate_hours` is a caller estimate per partition, so the budget is only as good as the
  estimate. A measured per-partition cost can replace it later without changing the plan shape.
- `AssetDecl` reads its own pipeline keys `dataset.contract_version` and
  `dataset.expected_arrival`; `schema.version` stays step-scoped and is not used.
