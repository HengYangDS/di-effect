# Proposal: Orchestration IR and Resource Projection

## Why

DR-0059's Change sequence makes "Orchestration and resource projection" the step after the run
manifest, cut, pin and expiry: the kit declares the orchestration IR (`AssetDecl`, `Cut`, `Check`,
`LatePolicy`, `Resource`), the adapters project cpu and memory to the Pod, one export pipeline runs
on a real orchestrator, and backfill stays in budget. Its acceptance is that one export pipeline
runs on a real orchestrator, a partition Pod carries requests, limits and a service account, and
backfill stays in budget. The repository has a compiled orchestration plan and four provider
adapters, but no orchestration IR declarations, no Pod projection, no backfill budget, and only
`pool` and `pool_slots` reach an adapter; `resource.cpu` and `resource.memory_mb` never reach a
Pod.

## What Changes

- Add `di_effect_orchestration.runtime.ir`: validated immutable `Resource`, `LatePolicy`, `Check`,
  `AssetDecl`, `Backfill` and `BackfillPlan` declarations, the `Cut` re-export from the run
  manifest, the metadata readers, and `plan_backfill`, which selects partitions in order while
  their CPU core-hours stay within `backfill.budget_core_hours` and defers the rest.
- Extend `CompiledOrchestrationTask` and `CompiledOrchestrationPlan` with the declarations read
  from metadata (`resource`, `late_policy`, `checks`; `assets`, `backfill`) and include them in
  their payloads.
- Add `resource.priority`, `resource.service_account`, `dataset.contract_version`,
  `dataset.expected_arrival`, `backfill.budget_core_hours`, `backfill.late_window` and
  `backfill.order` to the metadata policy registry; a quarantine late policy requires the window.
- Add `di_effect_orchestration.platforms.kubernetes`: `build_pod_manifest`, which projects a
  `Resource` into a partition Pod whose requests and limits equal the declared cpu and memory,
  whose service account, priority class and Kueue LocalQueue label are the declared ones, which
  passes the engine memory limit in `DI_EFFECT_ENGINE_MEMORY_MB`, and which refuses a missing
  service account or an engine memory limit above the Pod's.
- Map Dagster's run tags to `resource.cpu`, `resource.memory_mb`, `resource.service_account` and
  `resource.priority`, beside Airflow's existing `cpu` and `memory_mb` policy.
- Prove one export pipeline runs on the real Dagster in-process execution engine, with its Pod
  manifest and backfill plan derived from the same compiled task.
- Add the `pipeline-ir` spec delta and the guide
  `docs/guides/data-platform/orchestration-and-resource-projection.md` with its index row.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: adds the orchestration IR declarations, resource projection to the Pod, the
  backfill budget and the Dagster execution of a compiled export pipeline.

## Impact

- `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/ir.py` and
  `platforms/kubernetes.py` (new); `runtime/compiled/plan.py`, `runtime/compilation.py` and
  `runtime/providers/registry.py` (modified).
- `packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml` (seven keys).
- `docs/guides/data-platform/orchestration-and-resource-projection.md` and the guide index.
- Out of scope: a Kubernetes cluster apply of the Pod manifest, an Airflow stack or scheduler
  daemon run, and the orchestrator's cut record and the identity Change (step 6).
