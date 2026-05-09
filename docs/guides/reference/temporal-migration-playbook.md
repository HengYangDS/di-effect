# Temporal Runtime Playbook

- **Doc ID**: DOC-GUIDE-032
- **Status**: Active
- **Last Updated**: 2026-04-23
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

## Purpose

> **Section Goal**: Define the canonical Temporal-first operating model for autonomy scheduling.

This playbook defines how runtime scheduling, worker execution, recovery, and scaling operate after
cutover to Temporal as the single scheduler ownership path.

---

## Canonical Runtime Model

> **Section Goal**: Remove ambiguity about the only supported scheduling architecture.

- Scheduling ownership: `di-effect repo temporal schedules`
  `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules` `__main__.py`
  ([source][ref-1]).
- Runtime ownership: Docker compose services indexed in
  [`tools/autonomy/README.md`](../../../tools/autonomy/README.md) (`runtime`, gate services,
  Temporal stack).
- Server ownership: Temporal server runs as `temporalio/server` with explicit PostgreSQL schema
  initialization; `temporalio/auto-setup` is not a canonical runtime image.
- Operator ownership: Temporal CLI, namespace convergence, search-attribute convergence, and
  diagnostic probes run through `temporal-admin-tools`, not the server container.
- Local persistence ownership: repo-owned PostgreSQL for the Temporal stack runs in Docker and
  persists under `var/tools/autonomy/`; host-native local PostgreSQL is non-canonical residue.
- Namespace ownership: canonical namespace is `di-effect` with explicit retention/owner metadata.
- Worker ownership: package rooted at
  `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker` `__main__.py`
  ([source][ref-2]) with schedule, naming, contract, execution, and visibility semantics owned by
  `packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal` ([source][ref-3]).
- Host startup tasks, host schedulers, and local daemon loops are non-canonical and treated as
  residue only.

Kernel note:

- Temporal is the durable transition executor.
- Git, OpenSpec, and GitLab remain outside the runtime substrate.
- JSONL reports remain projections of runtime state, not the truth center.

---

## Platform Role Matrix

> **Section Goal**: Distinguish durable execution shells from external orchestrator adapters.

| Technology       | Shell role                          | Canonical role in this repository                | Must not become                                  |
| ---------------- | ----------------------------------- | ------------------------------------------------ | ------------------------------------------------ |
| Temporal         | durable execution shell             | repo-system unattended runtime owner             | external DAG adapter only                        |
| Argo Workflows   | potential worker or execution shell | future replacement or deployment-specific shell  | second co-equal durable executor beside Temporal |
| Airflow          | external DAG adapter                | capability-rail batch or schedule orchestration  | repo-kernel runtime owner                        |
| Dagster          | external asset or job adapter       | capability-rail asset-aware orchestration        | repo-kernel runtime owner                        |
| Prefect          | external flow adapter               | optional capability-specific flow orchestration  | repo-kernel runtime owner                        |
| DolphinScheduler | external process-definition adapter | optional capability-specific batch orchestration | repo-kernel runtime owner                        |

The key split is structural, not brand-driven:

- Temporal and a future Argo shell belong to the durable execution decision family.
- Airflow, Dagster, Prefect, and DolphinScheduler belong to the external adapter family.

---

## Interaction Model

> **Section Goal**: Show how Temporal composes with the rest of the kernel and why other tools stay
> external.

| Surface or mechanism                        | Relationship to Temporal                                                                                                                    |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| OpenSpec                                    | Defines governed change intent and live behavioral truth; it does not become the runtime substrate.                                         |
| `execution_ir`                              | Provides the execution boundary that Temporal worker flows consume; a future Argo shell would need the same seam.                           |
| Chronicle and runtime facts                 | Record judged execution outputs; reports remain projections rather than truth owners.                                                       |
| Worktrees, control plane, GitLab            | Trigger, inspect, or project transition state without owning durable execution truth.                                                       |
| Airflow, Dagster, Prefect, DolphinScheduler | Project explicit compiled orchestration sources into external control-plane artifacts; they do not define canonical repo runtime readiness. |

This is the repo's intended chemistry:

- `subject -> contract -> execution_ir -> Temporal worker shell -> chronicle_ir`
- `PipelineSpec -> compile_orchestration_source() -> external adapter ->
  Airflow/Dagster/Prefect/DolphinScheduler payload`

Those are related rails, but they are not the same runtime contract.

---

## Required Services

> **Section Goal**: Define minimum live topology for healthy operation.

Autonomy runtime stack:

- `runtime`
- `gate-dev`
- `gate-ci`
- `gate-docs`
- `gate-security`

Temporal stack:

- `temporal-postgres`
- `temporal`
- `temporal-admin-tools`
- `temporal-ui`
- `temporal-worker`

Initialization jobs:

- `temporal-schema`: one-shot PostgreSQL schema creation/update.
- `temporal-create-namespace`: one-shot canonical namespace creation before workers start.

Persistence path:

- `var/tools/autonomy/temporal-postgres/` for repo-owned local PostgreSQL state

---

## Control Commands

> **Section Goal**: Provide operator-safe, deterministic command surface.

Canonical control surfaces:

- `di-effect repo temporal runtime`
  `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py`
  ([source][ref-4])
- `di-effect repo temporal schedules`
  `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules` `__main__.py`
  ([source][ref-5])
- `di-effect repo autonomy lifecycle-audit` ([`lifecycle_audit.py`][ref-6])

Runtime lifecycle:

```bash
di-effect repo temporal runtime start
di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status
di-effect repo temporal runtime recover --require-running --require-healthy
di-effect repo temporal runtime stop
```

Temporal lifecycle:

```bash
di-effect repo temporal runtime start
di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status --max-timed-out-workflows 0
di-effect repo temporal runtime recover --require-running --require-healthy
di-effect repo temporal runtime stop
```

Temporal schedules:

```bash
di-effect repo temporal schedules apply
di-effect repo temporal schedules doctor --require-present --require-active
di-effect repo temporal schedules remove
```

Host residue cleanup (non-runtime ownership):

```bash
di-effect repo autonomy lifecycle-audit --strict
di-effect repo cleanup artifacts --apply
```

---

## Recovery Protocol

> **Section Goal**: Standardize incident response and avoid ad-hoc rollback logic.

1. Run `di-effect repo temporal runtime doctor`.
1. If host residue is reported, run `di-effect repo cleanup artifacts --apply`.
1. Run `di-effect repo temporal schedules doctor`; if not healthy, run
   `di-effect repo temporal schedules apply`.
1. Run `di-effect repo temporal runtime doctor --probe-workflow-status`.
1. If still unhealthy, run
   `di-effect repo temporal runtime recover --require-running --require-healthy` and re-run doctor.

---

## Observability Baseline

> **Section Goal**: Define required evidence outputs for unattended governance.

- `var/artifacts/autonomy/autonomy_runtime_report.json`
- `var/artifacts/autonomy/temporal_runtime_report.json`
- `var/artifacts/autonomy/temporal_schedules_report.json`
- `var/artifacts/autonomy/temporal_runtime_facts.jsonl`
- `var/tools/autonomy/runtime/runtime_state.json`

Use these artifacts as the primary source for runtime health, schedule status, and workflow state.

They are operator projections. They do not replace canonical runtime state or Chronicle.

---

## Scaling and Performance

> **Section Goal**: Define practical scale-up knobs before code-level optimization.

Primary scaling knobs:

- Increase worker replica count (`temporal-worker`) for queue throughput.
- Separate heavy lanes into dedicated task queues when contention appears.
- Tune schedule intervals per lane (`single-agent-cycle`, `opportunity-discovery`, `learning-*`)
  rather than adding host timers.
- Enforce failure-rate and running-workflow thresholds via `di-effect repo temporal runtime doctor`.
- Keep CLI-driven runtime diagnostics on the admin-tools sidecar so server images can stay focused
  on the Temporal service process.

Preferred modernization path:

- Keep orchestration in Temporal schedules/workflows.
- Keep execution boundary in Docker gate/runtime services.
- Prefer mature observability stack (OpenTelemetry + Prometheus + Grafana) over ad-hoc probes.

---

## Governance Rule

> **Section Goal**: Capture hard constraints for future changes.

- Any new unattended scheduling requirement must be implemented as Temporal schedule/workflow.
- Host cron/Task Scheduler/systemd/launchd ownership must not be introduced.
- Repo-owned local PostgreSQL required by canonical runtime stacks must run in Docker; host-native
  local database setup is not an acceptable canonical path.
- Any future Argo Workflows adoption MUST replace or sit under the same single durable execution
  authority; it MUST NOT create a second co-equal repo runtime beside Temporal.
- Airflow, Dagster, Prefect, and DolphinScheduler MAY have targeted validation or capability
  workflows, but they MUST NOT redefine canonical repo-kernel runtime readiness.
- New control surfaces must integrate with the existing runtime command plane
  (`di-effect repo temporal runtime`, `di-effect repo temporal admin`,
  `di-effect repo temporal schedules`, `di-effect repo temporal worker`) rather than creating
  parallel schedulers.

[ref-1]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
[ref-2]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker/__main__.py
[ref-3]: ../../../packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal
[ref-4]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py
[ref-5]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
[ref-6]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
