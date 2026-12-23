---
subject: di-effect:guides:data-platform:orchestration-and-resource-projection
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Orchestration IR and Resource Projection

DR-0059's Change sequence makes orchestration and resource projection the step after the run
manifest and pins. The orchestrator owns when, which partition and which cut, and the backfill
budget; the kit's IR owns the graph. This page describes the declarations in
`di_effect_orchestration.runtime.ir`, the Kubernetes partition Pod shell in
`di_effect_orchestration.platforms.kubernetes`, and the backfill budget.

---

## IR declarations

`di_effect_orchestration.runtime.ir` holds one validated immutable model per declaration:

| Declaration  | Fields that matter                                                                                              | Source metadata                                                                                                                                              |
| ------------ | --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `Resource`   | `cpu`, `memory_mb`, `queue`, `priority`, `service_account`                                                      | `resource.cpu`, `resource.memory_mb`, `resource.queue`, `resource.priority`, `resource.service_account`                                                      |
| `LatePolicy` | `policy` (`drop`, `reprocess`, `quarantine`), `window`                                                          | `backfill.late_policy`, `backfill.late_window`                                                                                                               |
| `Check`      | `id`, `target`, `check_class` (`dqc`, `compare`, `reconcile`), `blocking`, `timeout_s`, `result_table`          | `quality.checks`, `quality.severity`                                                                                                                         |
| `AssetDecl`  | `dataset_id`, `partitions`, `contract_version`, `expected_arrival`, `owner`, `classification`, `retention_days` | `dataset.id`, `partition.key`, `dataset.contract_version`, `dataset.expected_arrival`, `dataset.owner`, `dataset.classification`, `lifecycle.retention_days` |
| `Backfill`   | `budget_core_hours`, `max_runs`, `order`                                                                        | `backfill.budget_core_hours`, `backfill.max_runs`, `backfill.order`                                                                                          |
| `Cut`        | the run manifest's cut vector                                                                                   | re-exported from `di_effect_data.io.storage.lakehouse.run_manifest`                                                                                          |

A quarantine late policy requires `backfill.late_window`; without it the policy is refused. The
compiled plan (`CompiledOrchestrationPlan`) carries the asset declaration and backfill, and each
compiled task carries its `Resource`, `LatePolicy` and `Check` declarations, so every adapter sees
the same values. `CompiledOrchestrationTask.to_payload()` and `CompiledOrchestrationPlan.to_payload()`
include them.

`resource.priority` and `resource.service_account` are step keys. `dataset.contract_version`,
`dataset.expected_arrival`, `backfill.budget_core_hours`, `backfill.late_window` and
`backfill.order` are pipeline keys. All seven are declared in
`di_effect_data/pkgdata/policy/registry.toml`. A blank optional text is read as absent; a bare
string passed as `AssetDecl.partitions` is refused instead of split into characters.

---

## Resource projection to the Pod

`build_pod_manifest(resource, name=..., image=..., engine_memory_mb=..., command=..., env=...)`
returns a Kubernetes `Pod` manifest:

- `spec.containers[0].resources.requests` and `limits` both equal `cpu` and `memory_mb` from the
  `Resource` (`cpu` as a Kubernetes quantity, `1.5` as `1500m`; memory as `2048Mi`).
- `spec.serviceAccountName` is `resource.service_account`. A Pod without one is refused: a
  partition runs under a prebuilt workload identity.
- `spec.priorityClassName` is `resource.priority` when it is set.
- `metadata.labels["di-effect/queue"]` and the Kueue label
  `kueue.x-k8s.io/queue-name` are `resource.queue`: the queue maps to a Kueue LocalQueue.
  `Resource.queue` must be a Kubernetes label value (lowercase or uppercase letters, digits, `-`,
  `_`, `.`, at most 63 characters across the repository's queues such as `hot_path`).
- `engine_memory_mb` is the engine's memory limit; it defaults to `resource.memory_mb`, must be a
  positive integer not higher than `resource.memory_mb`, and is passed in the container environment
  as `DI_EFFECT_ENGINE_MEMORY_MB` (user `env` must not set that name).
- `metadata.name` must be a Kubernetes DNS-1123 subdomain name; a fractional `cpu` rounds up to
  millicores (`0.0005` becomes `1m`, never `0m`).

The provider registries carry the same resource facts onward: Airflow's policy maps
`resource.cpu` to `cpu` and `resource.memory_mb` to `memory_mb`; Dagster's `run_tags` carry
`resource.cpu`, `resource.memory_mb`, `resource.service_account` and `resource.priority`. Pipeline
metadata lands in the job's `run_tags`; step metadata lands in the op's `tags`.

No Kubernetes cluster is started by the tests: the Pod manifest is checked structurally. Applying
the manifest to a cluster and reading the Pod's requests, limits and service account back from the
API is not yet run.

---

## Backfill budget

`backfill.max_runs` is a concurrency limit, not a budget. The budget is
`Backfill.budget_core_hours`. `plan_backfill(partitions, resource=..., estimate_hours=..., backfill=...)`
orders the partitions (`oldest_first` or `newest_first`), costs each partition `resource.cpu *
estimate_hours` core-hours, selects partitions while the cumulative cost stays within the budget,
and defers the rest starting with the first partition that would exceed it. The comparison allows
a floating-point tolerance of `1e-9` core-hours, so `0.1 * 3` fits a `0.3` budget. A repeated
partition (compared after conversion to text), a non-positive estimate or budget is refused.

---

## Running an export pipeline on Dagster

`tests/unit/di_effect_orchestration/test_dagster_export_run.py` compiles a two-step export pipeline
with a `Resource`, checks and a backfill budget, projects it with the Dagster adapter
(`build_dagster_projection_bundle(source, include_job=True).projection("job")`), and runs the job
on Dagster's in-process execution engine. The test asserts the exported partition file and builds
the partition Pod manifest and backfill plan from the same compiled task. No Airflow stack or
scheduler daemon is run.
