# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Collaboration Session Has One Coordinator

Each active collaboration session MUST have exactly one coordinator responsible for ordering,
scope splitting, role assignment, handoff quality, proof closure, and closeout readiness.

#### Scenario: session ordering has one owner

- GIVEN multiple agents or humans can participate in one governed transition
- WHEN the transition is active
- THEN the session MUST identify one coordinator
- AND worker roles MUST execute bounded tasks under that coordinator's role plan rather than
  independently inventing task truth

#### Scenario: coordinator is not a semantic owner

- GIVEN a coordinator routes work across subjects and agents
- WHEN subject meaning, accepted architecture, proof verdict, or Chronicle facts are needed
- THEN the coordinator MUST defer to the subject owner, accepted normative records, evidence, and
  Chronicle
- AND coordinator state MUST NOT outrank Tao, ADR, DEC, OpenSpec, owner contracts, or judged facts

### Requirement: Mutation-Capable Governance Requires Safe Coordination State

The control plane MUST fail closed before mutation-capable governance modes are promoted when dirty
peer worktrees, unbounded carriers, mutation-disabled markers, or stale presence can make shared
state unsafe.

#### Scenario: dirty peer blocks block or auto promotion

- GIVEN a peer worktree has unresolved dirty state
- WHEN a governance runtime is configured for block or auto mode
- THEN promotion to that mutation-capable behavior MUST be blocked or explicitly break-glass
  governed
- AND observe or advise behavior MAY continue when it does not mutate shared state

#### Scenario: optional observe and advise adapters do not bypass mutation safety

- GIVEN observe or advise runtime adapters can scan, run proofs, publish evidence refs, publish
  Chronicle refs, or publish projection refs
- WHEN dirty peer worktrees or mutation-disabled markers are present
- THEN those adapters MUST NOT promote the transition to block, auto, rollback, or mutation-capable
  behavior
- AND any shared-state writes still require the same safe coordination state as other
  mutation-capable governance paths

#### Scenario: real Chronicle compaction waits for safe workspace state

- GIVEN Chronicle or control-plane carrier compaction would rewrite shared local runtime state
- WHEN dirty peer worktrees or mutation-disabled markers are present
- THEN the runtime MUST use dry-run reporting or fail closed
- AND it MUST NOT perform real compaction until the unsafe peer state is resolved or explicitly
  governed

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, and capsule carriers MUST remain bounded previews with
artifact references for deep recovery.

#### Scenario: board does not become a full memory dump

- GIVEN many stale peers, handoffs, notes, or coordination edges exist
- WHEN board or status renders default human or agent context
- THEN the surface MUST summarize counts, blockers, next actions, and artifact refs
- AND high-cardinality details MUST be truncated or moved to referenced artifacts with counts and
  truncation metadata

#### Scenario: handoff packet records proof and closeout fields

- GIVEN a task is handed off or paused
- WHEN its handoff packet is written
- THEN it MUST include next action, owner surface, proof closure, proof commands, closeout commands,
  changed paths, blockers, assumptions, and rollback notes when applicable
- AND missing required closeout fields MUST keep the task visibly not closeout-ready
