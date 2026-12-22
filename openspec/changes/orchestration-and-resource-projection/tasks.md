# Tasks

## 1. Orchestration IR declarations

- [x] 1.1 Add the orchestration IR module. Done when `runtime/ir.py` holds `Resource`, `LatePolicy`,
      `Check`, `AssetDecl`, `Backfill`, `BackfillPlan`, `plan_backfill` and the `Cut` re-export,
      invalid values are refused, and each model has a deterministic payload.
- [x] 1.2 Read the declarations from metadata at compile time. Done when `CompiledOrchestrationTask`
      and `CompiledOrchestrationPlan` carry `resource`, `late_policy`, `checks` and `assets`,
      `backfill`, their payloads include them, and the four new keys are in the policy registry.

## 2. Resource projection to the Pod

- [x] 2.1 Add the Kubernetes partition Pod shell. Done when `platforms/kubernetes.py` projects a
      `Resource` into a Pod whose requests and limits equal the declared cpu and memory, sets the
      service account, priority class and queue label, and refuses a missing service account or an
      engine memory limit above the Pod's.
- [x] 2.2 Carry cpu and memory in the provider projections. Done when Dagster's run tags map
      `resource.cpu`, `resource.memory_mb`, `resource.service_account` and `resource.priority`,
      beside Airflow's `cpu` and `memory_mb` policy.

## 3. Backfill budget

- [x] 3.1 Bound a backfill by core-hours. Done when `plan_backfill` selects partitions in declared
      order inside `backfill.budget_core_hours`, defers the rest, never overspends, and refuses a
      repeated partition or a non-positive estimate or budget.

## 4. Orchestrator proof

- [x] 4.1 Run one export pipeline on Dagster. Done when the test compiles a two-step export
      pipeline, builds the Dagster job through the adapter, runs it with `execute_in_process`,
      asserts the exported partition file, and derives the Pod manifest and backfill plan from the
      same compiled task.

## 5. Guide and specification

- [x] 5.1 Write the guide. Done when
      `docs/guides/data-platform/orchestration-and-resource-projection.md` describes the IR
      declarations, the Pod shell, the backfill budget and the Dagster run, and the guide index
      lists it.
- [x] 5.2 Add the `pipeline-ir` delta. Done when its scenarios name the tests that falsify them and
      `openspec validate --all --strict --json` passes.
