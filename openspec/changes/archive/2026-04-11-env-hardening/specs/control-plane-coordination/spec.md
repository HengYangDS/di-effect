# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Task Execution Registry Resolves Through The Active Runtime Context

The control plane MUST persist task-execution state through the shared agents runtime directory
resolved from the active checkout/runtime context so claims, handoffs, and executions observe one
consistent mutable state root.

#### Scenario: execution registry path reuses the shared agents runtime directory

- GIVEN a claim, execution mutation, or state reader runs from a recognizable repository checkout
- WHEN it resolves the execution registry location
- THEN it MUST derive `executions.json` from the shared agents runtime directory for that runtime
  context
- AND claim, handoff, and execution helpers MUST observe the same resolved state root

#### Scenario: active execution lookup ignores retired records

- GIVEN multiple execution records exist for one task and at least one older record is retired
- WHEN the control plane resolves the active execution for that task
- THEN it MUST prefer the latest non-retired mutable record
- AND retired records MUST NOT be projected as the live mutable execution

### Requirement: Bootstrap-Enabled Claims Rebind Through The Canonical Linked Worktree

Claim-capable entry surfaces MUST re-run a bootstrap-enabled claim from the canonical linked task
worktree before they persist mutable claim or execution state from the primary checkout.

#### Scenario: primary checkout claim replays in the task worktree

- GIVEN an operator invokes a bootstrap-enabled claim-capable CLI from the primary checkout
- WHEN the command resolves the task branch binding
- THEN it MUST create or reuse the canonical linked task worktree for that branch
- AND it MUST re-run the claim inside that linked worktree before mutable state is written
- AND a recursion guard MUST prevent the child claim from bootstrapping itself again

#### Scenario: replayed claim converges checkout metadata across claim and execution state

- GIVEN a bootstrap-enabled claim replays inside the linked task worktree
- WHEN the claim and execution records are persisted
- THEN both records MUST carry the linked worktree checkout root and checkout branch
- AND the primary checkout path MUST NOT remain as the mutable execution binding for that task
