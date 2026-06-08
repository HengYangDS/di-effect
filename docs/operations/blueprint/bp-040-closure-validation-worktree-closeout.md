---
Status: active
Date: 2026-06-08
---

# Closure Validation Worktree Closeout

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Blueprint Index](README.md)
- **Execution authority**:
  [BP-032 Convergence Velocity And Close-First Execution
  Protocol](bp-032-convergence-velocity-and-close-first-execution-protocol.md)

## Purpose

This blueprint fixes the closeout rule for long-running AI Chat batches that discover tracked
artifact drift during closure validation.

The ruling is:

```text
Primary checkout coordinates.
Task worktrees change tracked files.
Closure validation drift is still a governed change.
```

---

## Closeout Rule

Closure validation may run from the primary checkout when it is read-only. If validation commands
produce tracked file changes, the batch must:

1. restore the primary checkout to a clean coordination state;
1. create or reuse one narrow `task/*` worktree for the closure artifact sync;
1. create an OpenSpec change when the batch phase is supposed to be OpenSpec-governed;
1. run the generator, validation, archive, commit, and local closeout inside that task worktree;
1. avoid cleaning unrelated task worktrees; and
1. return to the primary checkout only for the canonical closeout command.

This applies to DocOS registry and artifact drift, OpenSpec archive-state drift, generated decision
reports, generated package metadata, and any other tracked generated surface discovered while
proving the batch.

---

## Non-Goals

This rule does not require opening a task worktree for ignored local reports under `var/`, read-only
audits, or command output that does not modify tracked files.

It also does not authorize broad cleanup of unrelated worktrees. Existing unrelated task worktrees
remain their owners' local state unless a governed task explicitly owns them.

---

## Closure Sweep Minimum

A batch closeout should at least prove:

1. primary checkout is on `dev`;
1. task worktrees created by the batch are closed or intentionally preserved with evidence;
1. `di-effect repo openspec official validate --all` passes;
1. `di-effect repo openspec check live-spec-diff` passes;
1. `di-effect repo openspec check artifact-paths` passes;
1. `di-effect repo openspec check change-completeness` passes or reports no active changes;
1. scoped DocOS fast checks pass for the changed authority surfaces;
1. `git diff --check` passes; and
1. any tracked artifact drift from the sweep is closed through a task branch.
