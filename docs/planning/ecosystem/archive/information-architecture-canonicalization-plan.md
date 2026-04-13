# Information Architecture Canonicalization Plan

- **Status**: Transitional
- **Last Updated**: 2026-03-31
- **Current Authority**: [BP-001 Repository Mechanism Landscape](../../../operations/blueprint/bp-001-repository-mechanism-landscape.md); [BP-002 Local-First Pluggable Architecture](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md); [BP-009 Stability Window and Doc Governance Playbook](../../../operations/blueprint/bp-009-stability-window-and-doc-governance-playbook.md)
- **Archive Candidate**: Yes. Move to archive when DocOS governance flow and blueprint playbooks fully replace this file as operator entry.
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../cutover/README.md)
- **Owner**: Architecture Committee

## Purpose

Define the final, implementation-ready route to canonicalize repository information architecture for
enterprise internal operation, with OpenSpec-first governance, GitLab-first control authority,
Docker-first critical runtime, and IDE-neutral collaboration.

This plan is documentation-first and recovery-first: every step must be resumable from repository
artifacts without hidden chat memory.

______________________________________________________________________

## Canonical Override

This file is retained for migration planning continuity. Current canonical design and implementation
authorities are:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
- [`docs/operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md`](../../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)

Legacy runtime brand terms in this file are historical planning residue only.

______________________________________________________________________

## Non-Negotiable Constraints

- One normative design authority: OpenSpec ([`openspec/specs/`](../../../../openspec/specs/README.md), [`openspec/changes/`](../../../../openspec/changes/README.md), `openspec/decisions/`).
- One primary work-control authority at a time: GitLab-first in the target state.
- One critical runtime authority: Docker-first for gate-critical and release-critical lanes.
- One documentation authority: SSOT registry-backed docs under `docs/ssot`.
- No legacy residue after acceptance: no compatibility wrappers, re-export shims, or duplicate
  control planes.
- Explicit exception boundary remains valid: keep `di-effect-compat` and py36+ compatibility
  mechanisms.

______________________________________________________________________

## Canonical Information Topology (Target)

| Surface                                                       | Canonical Role                                          | Examples                                            | Anti-Pattern to Eliminate                  |
| ------------------------------------------------------------- | ------------------------------------------------------- | --------------------------------------------------- | ------------------------------------------ |
| [`openspec/specs/`](../../../../openspec/specs/README.md)     | Stable behavior specification                           | capability contracts, normative behavior            | implementation checklists mixed into specs |
| [`openspec/changes/`](../../../../openspec/changes/README.md) | Time-scoped change proposals and deltas                 | feature change packets, migration deltas            | permanent policy docs parked in changes    |
| `openspec/decisions/`                                         | Decision records and rationale                          | governance, architecture, runtime decisions         | scattered rationale in ad-hoc docs         |
| `docs/ssot/`                                                  | Reader-oriented knowledge system and operating guidance | runbooks, style guides, planning artifacts          | duplicate source-of-truth semantics        |
| [`scripts/`](../../../../scripts/README.md)                   | Executable automation and checks                        | gates, sync tools, rollout scripts                  | policy hidden only in scripts              |
| [`tools/agentic/`](../../../../tools/agentic/README.md)       | Dockerized external tool runtime                        | OpenSpec/SpecFact images + archived legacy adapters | host-only critical execution               |

Rule:

- If content defines what the system must be, it belongs to OpenSpec/decisions.
- If content explains how to operate/understand, it belongs to SSOT docs.
- If content executes policy, it belongs to scripts and must be traceable to docs.

______________________________________________________________________

## OpenSpec Domain Contract

### [`openspec/specs/`](../../../../openspec/specs/README.md)

- Stores durable behavior truths after acceptance.
- Must be stable and concise; avoid time-local migration chatter.

### [`openspec/changes/`](../../../../openspec/changes/README.md)

- Stores proposal packets before archival.

- Every packet must include:

  - scope and non-goals,
  - affected openspec/specs/decisions,
  - rollout and rollback,
  - evidence links.

### `openspec/decisions/`

- Stores decision records that explain tradeoffs and selected path.
- Every behavior-breaking or governance-breaking move must reference at least one decision artifact.

______________________________________________________________________

## Documentation Contract (DocOS + Registry)

- `docs/ssot/REGISTRY.md` remains the authoritative doc inventory.

- Planning docs are execution overlays, not replacements for OpenSpec truths.

- Naming must be semantic and stable; no opaque progress IDs as primary navigation.

- Every new planning document must define:

  - purpose,
  - boundaries,
  - acceptance criteria,
  - exact operator commands.

______________________________________________________________________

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

______________________________________________________________________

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

### Wave `legacy_erasure`

- Remove superseded wrappers/shims/re-export bridges and old process docs.
- Output: zero unresolved residue sentinel findings.

### Wave `operational_closeout`

- Run one end-to-end pilot proving human + multi-agent continuity.
- Output: closeout dossier with replayable commands and artifacts.

______________________________________________________________________

## Execution Streams Per Unattended Batch

Each unattended batch must advance at least three streams:

1. Governance stream: OpenSpec + decisions + registry consistency.
1. Runtime stream: Docker-first gates and execution boundary checks.
1. Collaboration stream: provider/IDE adapter correctness and checkpoint continuity.
1. Optional drift stream: SpecFact-driven drift remediation and closure.

A batch touching only superficial format/naming changes is invalid.

______________________________________________________________________

## Mandatory Evidence for Each Wave

- stage id and timestamp,
- exact commands executed,
- changed artifacts list,
- gate results,
- rollback pointer,
- next resumable action.

Evidence paths must remain under repository-controlled directories.

______________________________________________________________________

## Acceptance Criteria (Final)

- 100% behavior-changing work linked to OpenSpec and decision artifacts.
- 100% critical lanes executed under Docker-first policy.
- 100% stage transitions include checkpoint and handoff artifacts.
- 0 unresolved legacy residue findings on active branches.
- 0 dual-master authority violations.
- SSOT registry and documentation quality gates continuously green.

______________________________________________________________________

## Immediate Next Batch (Now)

1. Register this plan in planning indexes and SSOT registry.
1. Execute a repository-wide overlap scan for `openspec/specs/changes/decisions/docs` semantics.
1. Emit a cutover mapping table with keep/move/archive/delete classification.
1. Land first structure-cutover batch with evidence and rollback hooks.
1. Re-run full doc and policy gates before the next unattended cycle.

______________________________________________________________________

## References

- [Enterprise Agentic Master Execution Plan](enterprise-agentic-master-execution-plan.md)
- [Agentic Toolchain Runtime Stack](../../cutover/co-006-agentic-toolchain-runtime-stack.md)
- [Authority Lock GitLab Single-Master Plan](authority-lock-gitlab-single-master-plan.md)
- [Cutover Stage Orchestration Protocol](../../cutover/co-009-cutover-stage-orchestration-protocol.md)

______________________________________________________________________

## Archive Candidate Exit Conditions

1. Blueprint and DocOS documents provide complete keep/migrate/archive operational guidance.
1. Registry and policy checks no longer use this file as active authority reference.
1. Archive rehearsal completes with reversible pointers and no broken links in planning indexes.
