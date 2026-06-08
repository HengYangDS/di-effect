# Delta: OpenSpec SDD Control Plane Closure

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec workflow guidance MUST define a final batch-level local closure pass for
multi-phase SDD/OpenSpec work without authorizing cleanup outside completed task ids.

#### Scenario: batch closeout verifies completed OpenSpec task residue

- GIVEN an agent executes multiple SDD/OpenSpec phases as separate linked task worktrees
- WHEN the final phase has completed archive, commit, and task-branch closeout
- THEN the workflow MUST require batch-local verification that completed `task/openspec-*` branches
  and worktrees no longer appear
- AND it MUST require read-only task-closeout audit, worktree residue inspection, and
  `git worktree prune --dry-run` evidence
- AND unrelated dirty, retained, handoff, or experiment worktrees MUST remain outside cleanup scope
