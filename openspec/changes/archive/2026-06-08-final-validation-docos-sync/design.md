# Design: Final Validation DocOS Sync

---

## Context

During final validation, `di-effect docs check fast` can report generated DocOS artifacts as out of
date even when the semantic task branches are already closed. Running the generator from the primary
checkout can create tracked changes in `docs/_meta/**`.

The repository contract says tracked changes belong in linked `task/*` worktrees, with the primary
checkout staying on `dev` as coordination root.

---

## Decision

Add BP-040 and a change-lifecycle delta.

The new rule states that final validation may run read-only from the primary checkout, but tracked
drift discovered during final validation must be repaired in a narrow task worktree and closed
through local task closeout.

---

## Alternatives Considered

### Commit Generated Drift Directly On `dev`

Rejected. It violates the repository's worktree-first change rule and makes final validation a
hidden implementation path.

### Ignore Small Generated Drift

Rejected. A two-line generated metadata drift is still tracked repository truth and should be closed
through the same local governance path as larger changes.

### Clean Unrelated Worktrees During Final Sweep

Rejected. Unrelated task worktrees are separate local state. The final sweep should report them, not
delete or rewrite them.
