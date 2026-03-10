# Enterprise Agentic Master Execution Plan

- **Status**: Active
- **Last Updated**: 2026-03-10
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define one complete, execution-ready operating plan for enterprise internal collaboration across
humans and multi-agent workers, with OpenSpec design governance, GitLab-first control plane, and
Docker-first runtime enforcement.

---

## Scope

- End-to-end delivery model from requirement intake to operational closeout.
- Tool boundary model across OpenSpec, SpecKit, SpecFact, SpecKitty, GSD, TaskMaster AI, and
  provider adapters.
- IDE-neutral collaboration contract (JetBrains and VSCode parity through MCP/provider boundary).
- Evidence, checkpoint, rollback, and continuity requirements for unattended execution.

---

## Strategic Position

- This repository is an enterprise internal platform.
- Default authority stack:
  - source control and work control: GitLab-first;
  - design governance: OpenSpec (`specs/`, `decisions/`, `changes/`);
  - runtime governance: Docker-first for gate-critical and release-critical execution.
- GitHub, YouTrack, and IDE-specific workflows are adapters, not control-plane authorities.

---

## First-Principles Invariants

- One design truth: behavior-changing work must be represented in OpenSpec artifacts.
- One control-plane truth: at any time there is exactly one primary work-tracking authority.
- One runtime truth for critical lanes: release-critical execution must run in Docker-governed paths.
- One recovery contract: every stage transition emits checkpoint and handoff artifacts.
- No hidden compatibility residue: accepted replacements remove superseded paths instead of layering
  shims.
- Explicit exception boundary: retain `di-effect-compat` and py36+ compatibility mechanisms as
  documented platform constraints.

---

## Target Operating Model

| Layer                    | Responsibility                                 | Primary Owner Surface                         | Required Evidence                                          |
| ------------------------ | ---------------------------------------------- | --------------------------------------------- | ---------------------------------------------------------- |
| Design governance        | Intent, boundaries, decisions                  | OpenSpec (`specs/`, `decisions/`, `changes/`) | Spec/decision/change links in every behavior PR            |
| Work-control authority   | Queue, dependency, closure                     | GitLab-first provider boundary                | provider readiness report + issue linkage                  |
| Execution orchestration  | Parallel package/worktree operations           | SpecKitty + scripted workflow                 | package manifests + lane logs                              |
| Drift governance         | Code/spec divergence detection and closure     | SpecFact + remediation flow                   | drift reports + backlog links + closure evidence           |
| Runtime enforcement      | Deterministic gate and release execution       | Docker-first gate policy                      | gate logs + host rejection sentinel pass                   |
| Continuity governance    | Cross-dialog recoverability                    | checkpoint/handoff protocol                   | stage checkpoint JSON + handoff markdown                   |
| Documentation governance | SSOT consistency and long-term maintainability | DocOS + registry policy + quality gates       | filesystem-sourced registry sync + format/lint/link checks |

---

## Stage Program (Canonical)

| Stage ID               | Intent                                       | Completion Criteria                                                                     |
| ---------------------- | -------------------------------------------- | --------------------------------------------------------------------------------------- |
| `baseline_alignment`   | Align OpenSpec, planning, registry, checks   | Spec delta policy green, registry green, docs fast checks green                         |
| `provider_readiness`   | Validate provider boundary readiness         | provider gate green, bootstrap dry-run green, profile/provider compatibility green      |
| `authority_lock`       | Enforce single-master work-control authority | dual-master sentinel green, workflow summary contract green                             |
| `runtime_enforcement`  | Enforce Docker-first on critical lanes       | execution boundary green, host gate rejection sentinel behaves as expected              |
| `docs_governance`      | Stabilize documentation quality system       | DocOS checks green for active scope, policy inventory updated, contract backlog bounded |
| `drift_control`        | Close code/spec drift loop                   | drift pipeline runs on cadence, remediation loop automated with accountable owners      |
| `legacy_erasure`       | Remove superseded legacy residues            | legacy marker and residue sentinels green, no unresolved blocked residues               |
| `operational_closeout` | Demonstrate full pilot closure               | one complete end-to-end pilot closed with evidence and recovery proof                   |

---

## Delivery Streams and Batch Execution

To prevent local optimization and preserve global progress, every unattended batch must include work
from at least three streams:

1. Governance stream: OpenSpec + policy + registry + contracts.
1. Runtime stream: Docker-first gates + execution boundary + release path.
1. Collaboration stream: provider boundary + task/control-plane + checkpoint continuity.

Optional fourth stream:

1. Drift and quality stream: SpecFact drift remediation + docs governance debt reduction.

Batch validity rule:

- A batch is incomplete if it touches only naming/formatting without at least one governance or
  execution-contract advancement.

---

## Tooling Authority and Adapter Policy

| Capability                 | Primary                  | Adapter(s)                                 | Constraint                               |
| -------------------------- | ------------------------ | ------------------------------------------ | ---------------------------------------- |
| Design governance          | OpenSpec                 | SpecKit authoring accelerator              | OpenSpec required for behavior deltas    |
| Task/control authority     | GitLab-first provider    | YouTrack provider adapter                  | no dual-master truth                     |
| Decomposition automation   | TaskMaster AI            | DECP-2 local workflow                      | deterministic replay required            |
| Goal synthesis             | GSD                      | TaskMaster planning templates              | optional adapter, no control-plane truth |
| Parallel execution         | SpecKitty                | scripted worktree orchestration            | package isolation required               |
| Drift detection            | SpecFact                 | targeted local audit scripts               | measurable precision/recall floor        |
| IDE interaction            | IDE-neutral MCP contract | JetBrains AI Assistant, VSCode assistants  | adapter cannot become authority          |
| Runtime critical execution | Docker-first policy      | local convenience mode (non-critical only) | host bypass forbidden for critical lanes |

---

## IDE-Neutral Human + Multi-Agent Contract

- JetBrains and VSCode are both supported through the same provider and gate contracts.
- Any IDE-specific automation must terminate in repository-native scripts and policy checks.
- Review authority remains human-owned for:
  - architecture decisions;
  - control-plane changes;
  - gate waivers and rollback decisions.
- Multi-agent execution is allowed only with:
  - explicit package/worktree ownership;
  - non-overlapping write surfaces per batch;
  - checkpoint artifacts at every stage boundary.

---

## Operational Cadence

Daily:

1. Run stage preflight and provider readiness.
1. Execute unattended batch across at least three streams.
1. Capture checkpoint and handoff at session close.

Weekly:

1. Run strict full cutover stage rollout.
1. Review drift backlog and docs governance backlog.
1. Publish policy inventory and compliance deltas.

Release window:

1. Verify Docker-first critical lane evidence.
1. Confirm OpenSpec linkage completeness.
1. Enforce no unresolved legacy residue findings.

---

## Recovery and Cross-Dialog Continuity

- All batches must publish:
  - next stage;
  - blocking risks;
  - exact rerun commands;
  - artifact paths for evidence.
- Recovery target:
  - any new session can resume current stage and next action in under 10 minutes.

---

## Acceptance Metrics

| Dimension            | Metric                                                  | Target                   |
| -------------------- | ------------------------------------------------------- | ------------------------ |
| Traceability         | behavior PRs with valid spec/decision/change references | 100%                     |
| Provider correctness | provider readiness/authority lock gate pass rate        | 100% on release branches |
| Runtime governance   | critical-lane Docker-first compliance                   | 100%                     |
| Continuity           | stage transitions with checkpoint + handoff             | 100%                     |
| Legacy cleanup       | unresolved legacy sentinel findings                     | 0                        |
| Drift control        | high-severity drift items without owner                 | 0                        |
| Docs governance      | active-scope docs fast checks                           | green                    |

---

## Rollout Order (Implementation)

1. Keep `baseline_alignment`, `provider_readiness`, `authority_lock`, and `runtime_enforcement`
   continuously green.
1. Close `docs_governance` backlog in bounded waves, prioritizing high-reference entry docs.
1. Productionize `drift_control` with scheduled report and remediation ownership.
1. Run one complete `operational_closeout` pilot and publish closeout artifacts.

---

## Runtime Companion

- Containerized tool runtime details and image composition are defined in
  `08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md`.
- Canonical repository information topology and destructive cutover sequence are defined in
  `13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md`.

---

## Non-Goals

- Introducing a second control-plane authority in parallel with GitLab-first.
- Coupling process truth to any single IDE product surface.
- Preserving superseded legacy commands or wrapper layers after acceptance.

---

## Exit Condition

This plan is complete only when:

- all canonical stages are closed with evidence;
- the pilot closeout confirms end-to-end recoverability and governance compliance;
- no unresolved legacy residue remains in active governance surfaces.
