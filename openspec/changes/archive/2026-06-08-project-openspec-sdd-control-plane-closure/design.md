# Design: OpenSpec SDD Control Plane Closure

---

## Context

The OpenSpec change workflow already defines the lifecycle for one tracked task worktree. Long SDD
batches repeat that lifecycle across several task branches, then need one final local check that the
completed OpenSpec task ids have no remaining branch or worktree residue.

---

## Decisions

### Use existing local tools

The closure pass uses `di-effect repo task-branch audit-closeout`,
`di-effect repo cleanup worktree-residue`, `git branch --list`, `git worktree list`, and
`git worktree prune --dry-run`. No new command surface is introduced.

### Keep cleanup bounded

The checklist verifies completed OpenSpec task ids and safe sibling residue only. It explicitly does
not authorize deleting unrelated dirty, retained, handoff, or experiment worktrees.

### Keep final closure after task closeout

Batch closure runs after each phase has completed its own archive, commit, and
`di-effect repo task-branch closeout ... --delete` flow. That preserves the existing local branch
role contract.

---

## Consequences

- Multi-phase SDD work has one documented final local closure checkpoint.
- Operators can distinguish completed OpenSpec task residue from unrelated local state.
- The closure loop remains read-only unless an existing cleanup command explicitly owns a safe
  residue removal.
