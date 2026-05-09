# Proposal: Clarify Temporal Execution Boundaries

---

## Why

The repository already says that Temporal is the durable transition executor, but the active code
and package topology still blur three different roles: repo-kernel durable execution, external
orchestrator adapters, and future cluster-native worker fabrics. That blur keeps Temporal trapped as
"just another orchestrator helper" instead of the canonical worker shell for repo-system
transitions.

The result is architectural drag. It becomes harder to explain why Temporal is not Airflow or
Dagster, why Argo Workflows is not the same kind of choice as Airflow, and how OpenSpec, execution
IR, Chronicle, and runtime readiness should compose. This change makes those roles explicit and
aligns package boundaries with the kernel model.

---

## What Changes

In scope:

- define the canonical split between durable execution shells and external orchestrator adapters
- state how Temporal, Argo Workflows, Airflow, Dagster, Prefect, and DolphinScheduler differ in this
  repository
- bind repo-system unattended runtime readiness to the canonical Temporal stack instead of treating
  optional scheduler stacks as co-equal runtime owners
- move Temporal worker contract helpers into a worker-owned package namespace and update the related
  checks, scripts, and tests
- connect the positioning to `subject -> contract -> execution_ir -> transition -> chronicle`

Out of scope:

- implementing an Argo Workflows runtime or adapter in this change
- replacing Temporal as the current durable transition executor
- removing Airflow, Dagster, Prefect, or DolphinScheduler adapter support from the capability rail
- changing accepted core DI/effect semantics or rewriting the pipeline DSL

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=durable-transition-runtime; reuse=extend; change=the repository kernel MUST
  classify one canonical durable transition executor separately from external orchestrator adapters
  and MUST not treat optional scheduler stacks as co-equal repo-runtime owners
- `pipeline-ir`: subject=execution-ir-lowering; reuse=extend; change=execution_ir MUST remain the
  stable lowering between governed transitions, Chronicle evidence, and worker fabrics such as
  Temporal or a future Argo shell, while external DAG or asset orchestrators compile from pipeline
  graph projections instead
- `runtime-readiness`: subject=canonical-repo-runtime-readiness; reuse=extend; change=canonical repo
  unattended runtime readiness MUST evaluate the Temporal-owned durable execution stack and MUST
  treat Airflow, Dagster, Prefect, and DolphinScheduler validation as optional capability-rail proof
  rather than kernel readiness ownership
- `package-isolation`: subject=orchestration-worker-boundaries; reuse=extend; change=worker-fabric
  contract helpers MUST live under worker-owned namespaces instead of platform-adapter namespaces so
  package topology matches the kernel shell split

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-orchestration/src/di_effect_orchestration/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/temporal/domain_boundaries.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/`
  - `tests/unit/di_effect_orchestration/workers/temporal/`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/temporal_runtime/entrypoints/test_command_kernel.py
    ```

  - `docs/adr/accepted/adr-035-orchestration-adapter-contract.md`
  - Path:

    ```text
    docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
    ```

  - `docs/guides/reference/temporal-migration-playbook.md`

- Interfaces, migrations, or operational risks:

  - imports move from `di_effect_orchestration.platforms.temporal_autonomy` to the canonical
    `di_effect_orchestration.workers.temporal` namespace with no compatibility forwarding shell
  - docs and checks must agree that Temporal is the current durable execution shell and external
    schedulers remain optional adapters or targeted proof stacks
  - future Argo adoption stays possible, but only as a worker or execution-shell decision instead of
    a second co-equal kernel runtime
