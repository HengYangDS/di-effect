---
Status: stable
Date: 2026-04-14
---

# Information Architecture Canonicalization Plan

- **Status**: Archived
- **Last Updated**: 2026-03-31
- **Current Authority**: [BP-001 Repository Mechanism Landscape][ref-1];
  [BP-002 Local-First Pluggable Architecture][ref-2];
  [BP-009 Stability Window and Doc Governance Playbook][ref-3]
- **Archive Candidate**: Yes. Move to archive when DocOS governance flow and blueprint playbooks
  fully replace this file as operator entry.
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../cutover/README.md)
- **Owner**: Architecture Committee

## Purpose

Define the final, implementation-ready route to canonicalize repository information architecture for
enterprise internal operation, with OpenSpec-first governance, GitLab-first control authority,
Docker-first critical runtime, and IDE-neutral collaboration.

This plan is documentation-first and recovery-first: every step must be resumable from repository
artifacts without hidden chat memory.

---

## Canonical Override

This file is retained for migration planning continuity. Current canonical design and implementation
authorities are:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`][ref-4]
- `docs/operations/blueprint/bp-004-implementation-program-and-residue-erasure.md` ([source][ref-5])

Historical runtime brand terms in this file are historical planning residue only.

---

## Non-Negotiable Constraints

- One normative design authority: OpenSpec
  ([`openspec/specs/`](../../../../openspec/specs/README.md),
  [`openspec/changes/`](../../../../openspec/changes/README.md), `openspec/decisions/`).
- One primary work-control authority at a time: GitLab-first in the target state.
- One critical runtime authority: Docker-first for gate-critical and release-critical lanes.
- One documentation authority: SSOT registry-backed docs under `docs/ssot`.
- No historical residue after acceptance: no compatibility wrappers, re-export shims, or duplicate
  control planes.
- Explicit exception boundary remains valid: keep `di-effect-foundation` and py36+ compatibility
  mechanisms.

---

## Canonical Information Topology (Target)

| Surface                                                       | Canonical Role                                          | Examples                                                | Anti-Pattern to Eliminate                             |
| ------------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------- |
| [`openspec/specs/`](../../../../openspec/specs/README.md)     | Stable behavior specification                           | capability contracts, normative behavior                | implementation checklists mixed into specs            |
| [`openspec/changes/`](../../../../openspec/changes/README.md) | Time-scoped change proposals and deltas                 | feature change packets, migration deltas                | permanent policy docs parked in changes               |
| `openspec/decisions/`                                         | Decision records and rationale                          | governance, architecture, runtime decisions             | scattered rationale in ad-hoc docs                    |
| `docs/ssot/`                                                  | Reader-oriented knowledge system and operating guidance | runbooks, style guides, planning artifacts              | duplicate source-of-truth semantics                   |
| `di-effect`                                                   | Public repository command plane                         | repo checks, ops workflows, docs workflows              | direct package paths or noncanonical command surfaces |
| [`tools/agentic/`](../../../../tools/agentic/README.md)       | Dockerized external tool runtime                        | OpenSpec/SpecFact images + archived historical adapters | host-only critical execution                          |

Rule:

- If content defines what the system must be, it belongs to OpenSpec/decisions.
- If content explains how to operate/understand, it belongs to SSOT docs.
- If content executes policy, it belongs to scripts and must be traceable to docs.

---

## OpenSpec Domain Contract

### openspec/specs/

See [`openspec/specs/`](../../../../openspec/specs/README.md).

- Stores durable behavior truths after acceptance.
- Must be stable and concise; avoid time-local migration chatter.

### openspec/changes/

See [`openspec/changes/`](../../../../openspec/changes/README.md).

- Stores proposal packets before archival.
- Every packet must include:

  - scope and non-goals,
  - affected openspec/specs/decisions,
  - rollout and rollback,
  - evidence links.

### `openspec/decisions/`

- Stores decision records that explain tradeoffs and selected path.
- Every behavior-breaking or governance-breaking move must reference at least one decision artifact.

---

## Documentation Contract (DocOS + Registry)

- `docs/ssot/REGISTRY.md` remains the authoritative doc inventory.
- Planning docs are execution overlays, not replacements for OpenSpec truths.
- Naming must be semantic and stable; no opaque progress IDs as primary navigation.
- Every new planning document must define:

  - purpose,
  - boundaries,
  - acceptance criteria,
  - exact operator commands.

---

## Control-Plane and IDE Decoupling

### Work Tracking Adapter Layer

- Introduce and maintain a repository-native provider boundary:

  - GitLab provider as primary target,
  - YouTrack provider as adapter,
  - TaskMaster AI as decomposition/execution assistant.

- Enforce single-master authority lock in stage gates.

### IDE Adapter Layer

- JetBrains and VSCode both terminate into repository scripts and provider contracts.
- IDE plugins are productivity adapters only, never authority surfaces.

---

## Migration Waves (Semantic, No P-Numbering)

### Wave `authority_freeze`

- Freeze architecture principles and authority boundaries.
- Output: accepted decision updates and planning baseline.

### Wave `inventory_normalization`

- Build inventory of docs/spec/decision/change artifacts and detect overlaps.
- Output: overlap matrix and target mapping table.

### Wave `structure_cutover`

- Move/rename artifacts into canonical topology.
- Remove deprecated locations immediately after successful remap.
- Output: migration report and redirect matrix (temporary only where strictly required).

### Wave `policy_enforcement`

- Turn structural and naming rules into mandatory checks.
- Output: green gates for registry, naming, metadata, links, and contracts.

### Wave `runtime_lock`

- Enforce Docker-first on critical lanes and validate agentic runtime stack.
- Output: runtime evidence bundle and host-bypass rejection proof.

### Wave `historical_erasure`

- Remove superseded wrappers/shims/re-export bridges and old process docs.
- Output: zero unresolved residue sentinel findings.

### Wave `operational_closeout`

- Run one end-to-end pilot proving human + multi-agent continuity.
- Output: closeout dossier with replayable commands and artifacts.

---

## Execution Streams Per Unattended Batch

Each unattended batch must advance at least three streams:

1. Governance stream: OpenSpec + decisions + registry consistency.
1. Runtime stream: Docker-first gates and execution boundary checks.
1. Collaboration stream: provider/IDE adapter correctness and checkpoint continuity.
1. Optional drift stream: SpecFact-driven drift remediation and closure.

A batch touching only superficial format/naming changes is invalid.

---

## Mandatory Evidence for Each Wave

- stage id and timestamp,
- exact commands executed,
- changed artifacts list,
- gate results,
- rollback pointer,
- next resumable action.

Evidence paths must remain under repository-controlled directories.

---

## Acceptance Criteria (Final)

- 100% behavior-changing work linked to OpenSpec and decision artifacts.
- 100% critical lanes executed under Docker-first policy.
- 100% stage transitions include checkpoint and handoff artifacts.
- 0 unresolved historical residue findings on active branches.
- 0 dual-master authority violations.
- SSOT registry and documentation quality gates continuously green.

---

## Immediate Next Batch (Now)

1. Register this plan in planning indexes and SSOT registry.
1. Execute a repository-wide overlap scan for `openspec/specs/changes/decisions/docs` semantics.
1. Emit a cutover mapping table with keep/move/archive/delete classification.
1. Land first structure-cutover batch with evidence and rollback hooks.
1. Re-run full doc and policy gates before the next unattended cycle.

---

## References

- [Enterprise Agentic Master Execution Plan][ref-6]
- [Agentic Toolchain Runtime Stack][ref-7]
- [Authority Lock GitLab Single-Master Plan][ref-8]
- [Cutover Stage Orchestration Protocol][ref-9]

---

## Archive Candidate Exit Conditions

1. Blueprint and DocOS documents provide complete keep/migrate/archive operational guidance.
1. Registry and policy checks no longer use this file as active authority reference.
1. Archive rehearsal completes with reversible pointers and no broken links in planning indexes.

[ref-1]: ../../../operations/blueprint/bp-001-repository-mechanism-landscape.md
[ref-2]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-3]: ../../../operations/blueprint/bp-009-stability-window-and-doc-governance-playbook.md
[ref-4]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-5]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-6]: enterprise-agentic-master-execution-plan.md
[ref-7]: ../../archive/co-006-agentic-toolchain-runtime-stack.md
[ref-8]: authority-lock-gitlab-single-master-plan.md
[ref-9]: ../../archive/co-009-cutover-stage-orchestration-protocol.md
