# Design: Harden task closeout flow

______________________________________________________________________

## Context

The repository already exposes the local-first closure primitives:

- `integrate_task_branch` for proof-lane replay into `dev`
- `retire_task_worktree` for clean landed worktree cleanup
- `archive_task_branch_refs` for ref-only preservation and deletion

Those pieces are individually guarded, but they do not form one explicit closeout surface. The
existing `audit_worktree_residue` surface is also aimed at repo-named sibling/temp residue, not the
registered `task/*` worktrees and local task refs that operators must actually finish.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- make task-closeout backlog visible in one explicit report
- make the common local/offline finish path one explicit command
- reuse the current low-level helpers instead of inventing parallel git logic

**Non-Goals:**

- deleting dirty worktrees automatically
- changing reviewed `submit/*` publication flow
- collapsing all git helper commands into one opaque command

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec validate`
  - `python -m scripts.maintenance.archive_openspec_change`

- Repo-local extensions retained:

  - `integrate_task_branch`, `retire_task_worktree`, and `archive_task_branch_refs` remain the
    low-level local-first git helpers
  - the new audit and closeout surfaces compose those helpers; they do not replace the OpenSpec
    lifecycle authority

- Rejected parallel workflow:

  - overloading `integrate_task_branch` with implicit retirement was rejected because it hides a
    second destructive step behind an existing replay command

______________________________________________________________________

## Decisions

- Add a dedicated task-closeout audit surface instead of widening `audit_worktree_residue`.
  That existing audit owns sibling/temp residue. Task-closeout classification is a different
  operator question and needs branch/worktree-specific output.
- Add an explicit `closeout_task_branch` wrapper instead of changing the semantics of
  `integrate_task_branch`.
  The wrapper can compose integration, worktree retirement, and ref-only archival while keeping the
  low-level commands stable and explicit.
- Classify closeout readiness with patch-equivalent landing semantics.
  Pure graph ancestry is not enough because task commits may already be landed through replayed or
  cherry-picked equivalents.
- Fail closed when the target task worktree is dirty or when the operator is standing inside the
  worktree that would need to be removed.
  Closeout should not delete the current checkout or hide uncommitted work.

______________________________________________________________________

## Risks / Trade-offs

- Risk: another git helper surface could add operator confusion.
  Mitigation: position `closeout_task_branch` as the default finish path and document the older
  commands as lower-level building blocks.
- Risk: audit output could drift from actual cleanup semantics.
  Mitigation: compute classifications from the same landed/worktree checks used by the closeout
  helper.

______________________________________________________________________

## Migration Plan

- add the shared task-closeout helper module and wrapper scripts
- update docs to recommend `closeout_task_branch` for ordinary local/offline closure
- keep `integrate_task_branch`, `retire_task_worktree`, and `archive_task_branch_refs` available
  for advanced or partial flows

______________________________________________________________________

## Open Questions

- None.
