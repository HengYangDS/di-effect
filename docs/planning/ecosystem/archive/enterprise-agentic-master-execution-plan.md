# Enterprise Agentic Master Execution Plan

- **Status**: Transitional
- **Last Updated**: 2026-03-19
- **Status Note**: Archived source retained for migration-window pointer; see current authority below.
- **Current Authority**: [BP-002 Local-First Pluggable Architecture](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md); [BP-004 Implementation Program and Legacy Erasure](../../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md); [BP-008 Execution Wave Status and Next Batch](../../../operations/blueprint/bp-008-execution-wave-status-and-next-batch.md)
- **Archive Candidate**: Yes. Archived source for migration-window pointer retained at `planning/02/07`.
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../cutover/README.md)
- **Owner**: Architecture Committee

## Purpose

Define one complete, execution-ready operating plan for enterprise internal collaboration across
humans and multi-agent workers, with OpenSpec design governance, GitLab-first control plane, and
Docker-first runtime enforcement.

______________________________________________________________________

## Canonical Override

This file contains migration-era detail. For current execution and cleanup authority, prioritize:

- [BP-002 Local-First Pluggable Architecture](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
- [BP-004 Implementation Program and Legacy Erasure](../../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)
- [BP-007 W0 Baseline Freeze Conflict Matrix](../../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md)

Legacy runtime brand terms in this file are historical planning residue only.

______________________________________________________________________

## Scope

- End-to-end delivery model from requirement intake to operational closeout.
- Tool boundary model across OpenSpec, SpecFact, scripted execution adapters, and
  provider adapters.
- IDE-neutral collaboration contract (JetBrains and VSCode parity through MCP/provider boundary).
- Evidence, checkpoint, rollback, and continuity requirements for unattended execution.

______________________________________________________________________

## Strategic Position

- This repository is an enterprise internal platform.

- Default authority stack:

  - source control and work control: GitLab-first;
  - design governance: OpenSpec ([`openspec/specs/`](../../../../openspec/specs/README.md), `openspec/decisions/`, [`openspec/changes/`](../../../../openspec/changes/README.md));
  - runtime governance: Docker-first for gate-critical and release-critical execution.

- GitHub, YouTrack, and IDE-specific workflows are adapters, not control-plane authorities.

______________________________________________________________________

## First-Principles Invariants

- One design truth: behavior-changing work must be represented in OpenSpec artifacts.
- One control-plane truth: at any time there is exactly one primary work-tracking authority.
- One runtime truth for critical lanes: release-critical execution must run in Docker-governed paths.
- One recovery contract: every stage transition emits checkpoint and handoff artifacts.
- No hidden compatibility residue: accepted replacements remove superseded paths instead of layering
  shims.
- Explicit exception boundary: retain `di-effect-compat` and py36+ compatibility mechanisms as
  documented platform constraints.

______________________________________________________________________

## Constraint Coverage Matrix (Authoritative)

Map full-dialog constraints to enforceable rules so planning cannot drift into local interpretation.

| Constraint Theme                        | Hard Rule                                                                            | Enforcement Surface                                                  |
| --------------------------------------- | ------------------------------------------------------------------------------------ | -------------------------------------------------------------------- |
| Enterprise internal priority            | Internal delivery speed and recoverability override public-distribution optimization | GitLab-first operations, private runtime, checkpoint evidence        |
| GitLab-first and future OSS capability  | GitLab remains primary authority; GitHub remains export or mirror surface            | provider boundary and authority lock gates                           |
| IDE neutrality                          | JetBrains and VSCode are equal adapters; neither can become process authority        | script-first operations + MCP provider contract                      |
| YouTrack optional adapter               | YouTrack can integrate only through adapter mode, never as primary lifecycle source  | single-master sentinels + provider contract checks                   |
| Docker-first critical execution         | Gate-critical and release-critical lanes must execute in Docker-governed paths       | execution boundary policy + host rejection sentinel                  |
| Mature-tool reuse, no wheel reinvention | Prefer OpenSpec/SpecFact and provider-native APIs before custom orchestration        | replacement matrix + change evidence + architecture review           |
| No opaque phase naming                  | Operator-facing planning must use semantic stage IDs                                 | stage ledger docs + opaque marker checks                             |
| No compatibility residue                | Remove superseded wrappers, shims, re-exports after acceptance                       | no-shims policy checks + legacy residue checks                       |
| Explicit compatibility exception        | `di-effect-compat` and py36+ guards remain only as documented constraints            | scoped policy allowlist + compatibility checks                       |
| Docs-first and recovery-first execution | Every stage transition must emit replayable checkpoint and handoff artifacts         | continuity protocol + checkpoint tooling + rollout evidence contract |

______________________________________________________________________

## Target Operating Model

| Layer                    | Responsibility                                 | Primary Owner Surface                                                                                                                                      | Required Evidence                                          |
| ------------------------ | ---------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Design governance        | Intent, boundaries, decisions                  | OpenSpec ([`openspec/specs/`](../../../../openspec/specs/README.md), `openspec/decisions/`, [`openspec/changes/`](../../../../openspec/changes/README.md)) | Spec/decision/change links in every behavior PR            |
| Work-control authority   | Queue, dependency, closure                     | GitLab-first provider boundary                                                                                                                             | provider readiness report + issue linkage                  |
| Execution orchestration  | Parallel package/worktree operations           | Git worktree + scripted workflow                                                                                                                           | package manifests + lane logs                              |
| Drift governance         | Code/spec divergence detection and closure     | SpecFact + remediation flow                                                                                                                                | drift reports + backlog links + closure evidence           |
| Runtime enforcement      | Deterministic gate and release execution       | Docker-first gate policy                                                                                                                                   | gate logs + host rejection sentinel pass                   |
| Continuity governance    | Cross-dialog recoverability                    | checkpoint/handoff protocol                                                                                                                                | stage checkpoint JSON + handoff markdown                   |
| Documentation governance | SSOT consistency and long-term maintainability | DocOS + registry policy + quality gates                                                                                                                    | filesystem-sourced registry sync + format/lint/link checks |

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

## Tooling Authority and Adapter Policy

| Capability                 | Primary                    | Adapter(s)                                 | Constraint                               |
| -------------------------- | -------------------------- | ------------------------------------------ | ---------------------------------------- |
| Design governance          | OpenSpec                   | local spec authoring templates             | OpenSpec required for behavior deltas    |
| Task/control authority     | GitLab-first provider      | YouTrack provider adapter                  | no dual-master truth                     |
| Decomposition automation   | TaskMaster AI              | legacy local control-plane workflow        | deterministic replay required            |
| Goal synthesis             | GSD                        | TaskMaster planning templates              | optional adapter, no control-plane truth |
| Parallel execution         | Git worktree orchestration | scripted worktree orchestration            | package isolation required               |
| Drift detection            | SpecFact                   | targeted local audit scripts               | measurable precision/recall floor        |
| IDE interaction            | IDE-neutral MCP contract   | JetBrains AI Assistant, VSCode assistants  | adapter cannot become authority          |
| Runtime critical execution | Docker-first policy        | local convenience mode (non-critical only) | host bypass forbidden for critical lanes |

______________________________________________________________________

## Minimal Middle-Layer Architecture

To control complexity, keep exactly three repository-native integration boundaries:

1. Provider boundary for GitLab primary and optional adapters (YouTrack, others).
1. Runtime boundary for Docker-first critical execution.
1. Governance boundary for OpenSpec + SSOT evidence linkage.

Guardrails:

- no new abstraction layer is added unless it removes at least one existing path;
- no IDE plugin or external SaaS endpoint can bypass repository-native scripts;
- default operator workflow remains command-contract first and IDE independent.

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

## Semantic Execution Waves (No Opaque Numbering)

Execute stage closure using semantic wave names:

1. `governance_freeze`
1. `authority_alignment`
1. `runtime_lock`
1. `quality_stabilization`
1. `residue_erasure`
1. `pilot_closeout`

Rule:

- numeric phase labels are not allowed as primary operator-facing navigation.

______________________________________________________________________

## Recovery and Cross-Dialog Continuity

- All batches must publish:

  - next stage;
  - blocking risks;
  - exact rerun commands;
  - artifact paths for evidence.

- Recovery target:

  - any new session can resume current stage and next action in under 10 minutes.

______________________________________________________________________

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

______________________________________________________________________

## Portfolio Replication Template (Multi-Repo)

Replicate this operating model across internal repositories by parameterization rather than redesign.

| Parameter               | Meaning                              | Example                            |
| ----------------------- | ------------------------------------ | ---------------------------------- |
| `WORK_CONTROL_PRIMARY`  | Primary lifecycle authority          | `gitlab`                           |
| `WORK_CONTROL_ADAPTERS` | Optional adapters                    | `youtrack`                         |
| `MCP_PROFILE_PRIMARY`   | Default MCP profile                  | `gitlab-first`                     |
| `RUNTIME_CRITICAL_MODE` | Critical-lane runtime policy         | `docker-first`                     |
| `SPEC_SURFACE_ROOT`     | Design-governance root               | `openspec/specs/changes/decisions` |
| `EVIDENCE_ROOT`         | Checkpoint and handoff artifact root | `var/evidence/rollout`             |

Replication invariant:

- parameters may vary by repository, but single-master authority and Docker-first critical lanes
  cannot be removed.

______________________________________________________________________

## Internal-First with Future Open-Source Capability

The project is internal-first, not public-product first. Open-source capability is preserved through
a controlled export lane:

1. scrub internal identifiers and sensitive configuration.
1. validate contract and license checks.
1. publish mirror artifacts from GitLab authority state.

This preserves current enterprise efficiency without creating future migration dead ends.

______________________________________________________________________

## Rollout Order (Implementation)

1. Keep `baseline_alignment`, `provider_readiness`, `authority_lock`, and `runtime_enforcement`
   continuously green.
1. Close `docs_governance` backlog in bounded waves, prioritizing high-reference entry docs.
1. Productionize `drift_control` with scheduled report and remediation ownership.
1. Run one complete `operational_closeout` pilot and publish closeout artifacts.

______________________________________________________________________

## Runtime Companion

- Containerized tool runtime details and image composition are defined in
  `08-agentic-toolchain-runtime-stack.md`.
- Canonical repository information topology and destructive cutover sequence are defined in
  `13-information-architecture-canonicalization-plan.md`.

______________________________________________________________________

## Non-Goals

- Introducing a second control-plane authority in parallel with GitLab-first.
- Coupling process truth to any single IDE product surface.
- Preserving superseded legacy commands or wrapper layers after acceptance.

______________________________________________________________________

## Exit Condition

This plan is complete only when:

- all canonical stages are closed with evidence;
- the pilot closeout confirms end-to-end recoverability and governance compliance;
- no unresolved legacy residue remains in active governance surfaces.

______________________________________________________________________

## Archive Candidate Exit Conditions

1. `planning/02` has a single retained historical index entry and all other thematic files are mapped to authoritative blueprint docs.
1. Operator runbooks and gate scripts point to blueprint docs as first entry, with this file only as historical context.
1. Migration reviewers confirm this document is no longer needed as navigation root for active execution.
