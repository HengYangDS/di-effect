# Design: Clarify Temporal Execution Boundaries

---

## Context

The current repository already contains the right ingredients, but not one fully explicit runtime
story.

1. ADR-039 and the active blueprints say that Temporal is the durable transition executor.
1. ADR-041 distinguishes `adapter`, `worker`, `execution_ir`, and `chronicle_ir` as different
   structural roles.
1. `di_effect_orchestration.platforms` hosts Airflow, Dagster, Prefect, and DolphinScheduler
   adapters, but it also historically hosted `temporal_autonomy`, which is not an external adapter.
   It is the repo-system worker-fabric contract for Temporal schedules, workflow names, retry
   policy, and runtime-fact normalization, and it now converges under
   `di_effect_orchestration.workers.temporal`.
1. Data-platform docs correctly treat Airflow and Dagster as external orchestrators for capability
   workloads, but that distinction is not wired back into the repo-kernel runtime model.

That mismatch makes the architecture look flatter than it is. The repository needs a direct split
between external orchestrator adapters and durable execution shells.

---

## Goals / Non-Goals

**Goals:**

- make the shell split explicit: external adapters vs worker fabrics vs runtime readiness owners
- keep Temporal as the current canonical durable executor for repo-system unattended execution
- show why Argo Workflows belongs in the same decision family as Temporal, not in the same family as
  Airflow or Dagster
- align package topology, checks, and docs with the kernel grammar
- preserve future replaceability through `execution_ir` and Chronicle contracts

**Non-Goals:**

- adopt Argo Workflows in this change
- remove external orchestrator adapters from `di-effect-orchestration`
- make Airflow or Dagster part of default repo-kernel runtime readiness
- add compatibility alias modules for the moved Temporal worker domain helper

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - package-boundary checks that assert Temporal-domain imports bind to canonical package owners
  - ADR and runtime-playbook documentation that explain the repo-local kernel/runtime choice
  - targeted tests that prove package topology and Temporal-domain loading remain aligned

- Rejected parallel workflow:

  - a docs-only explanation without OpenSpec deltas or package-boundary changes, because that would
    leave the semantic contract, code layout, and validation surfaces out of sync

The selected capability granularity is the smallest stable owner model because the change touches
existing invariants that already belong to `kernel`, `pipeline-ir`, `runtime-readiness`, and
`package-isolation`. It does not justify a new top-level capability.

---

## Decisions

### 1. Split workflow technology by shell role, not by vendor name

This repository uses at least three different shell roles:

1. durable execution shell: owns long-running judged transition execution and worker semantics
1. external orchestrator adapter: compiles capability workflows into provider-native DAG, asset, or
   deployment artifacts
1. projection or trigger surface: starts runs, reports state, or mirrors decisions without becoming
   the truth owner

Temporal is the current durable execution shell. Airflow, Dagster, Prefect, and DolphinScheduler are
external orchestrator adapters. GitLab, dashboards, and CLI summaries remain projection or trigger
surfaces.

### 2. Argo Workflows belongs in the Temporal decision family, not in the Airflow family

Argo Workflows is relevant because it is a cluster-native workflow and worker substrate, not because
it is another DAG export target.

In this repository, a future Argo adoption would be judged as a `worker` and `execution_ir`
question:

1. can Argo consume the same execution inputs,
1. can it preserve the same Chronicle and judgment contracts, and
1. can it replace Temporal as the one durable executor without creating a second kernel runtime?

That is fundamentally different from Airflow or Dagster, which compile capability workflows from
pipeline graph projections and do not own the repo kernel.

### 3. External orchestrator adapters stay on the capability rail

Airflow, Dagster, Prefect, and DolphinScheduler remain useful, but their role is narrower:

1. compile `PipelineSpec` graph projections and metadata into provider-native payloads,
1. run capability workloads on their own operational planes, and
1. stay optional from the perspective of repo-kernel runtime readiness.

They must not become co-equal owners of repo-system unattended scheduling, Chronicle truth, or
kernel runtime readiness.

### 4. `execution_ir` is the durability seam

The repository keeps replaceability by preserving the lowering seam:

`subject -> contract -> execution_ir -> worker shell -> chronicle_ir`

Temporal consumes that seam in the documented baseline. A future Argo shell would consume the same
seam. External DAG or asset orchestrators compile from `PipelineSpec` or graph projections instead.
This prevents the pipeline export contract from silently becoming the runtime contract for
repo-kernel transitions.

### 5. Package topology must express the shell split directly

`di_effect_orchestration.platforms.temporal_autonomy` is misclassified because it is not an external
platform adapter. It is a worker-domain helper for Temporal.

Therefore the helper moves into the worker-owned `di_effect_orchestration.workers.temporal`
subpackage. No compatibility forwarding shell is kept, and no sibling prefix family remains in the
steady state. Consumers and checks move to the new path directly.

### 6. Runtime readiness stays Temporal-first for the repo-system rail

The canonical unattended repo runtime is still Temporal-first and Docker-first. Airflow, Dagster,
Prefect, and DolphinScheduler can still have tool-specific validation, but they are not part of the
kernel readiness contract.

This keeps one durable execution owner at a time and avoids reopening the "second durable workflow
platform" problem that ADR-039 already rejected.

---

## Risks / Trade-offs

- Import-path churn: direct imports must move to the worker namespace. Mitigation: update all
  tracked consumers and boundary checks in one change; do not keep alias residue.
- Argo remains conceptual in this round. Mitigation: document the decision family explicitly so a
  future adoption has the right boundary.
- Terminology drift across repo-system and capability rails. Mitigation: update ADR and playbook
  text together so the distinction is explicit and repeated the same way.

---

## Migration Plan

- add OpenSpec deltas for kernel, execution IR, runtime readiness, and package-isolation behavior
- update ADR-035 and ADR-039 so the architecture says the same thing as the change
- update the Temporal runtime playbook to include the cross-engine role matrix and interaction model
- move `temporal_autonomy.py` into `di_effect_orchestration.workers`, then converge the resulting
  `temporal_autonomy_*` family into `di_effect_orchestration.workers.temporal/*`
- update scripts, runtime config loaders, tests, and domain-boundary checks to the new Temporal
  worker path
- run targeted OpenSpec and unit validation

---

## Open Questions

- should `di_effect_orchestration` eventually grow a broader execution-shell namespace beyond the
  current `workers` family if multiple durable fabrics are implemented
- if Argo is adopted in a follow-up change, should the repo expose it as a replacement shell only or
  also as a deployment-specific shell beside Temporal under a single higher-level runtime authority
