# Design: Harden task closeout review guards

______________________________________________________________________

## Context

`audit_task_closeout` and `closeout_task_branch` already share the same local-first lifecycle, but
they currently treat any clean unlanded task branch as closeout-ready. That works for small scoped
branches, but it breaks down for long-lived worktrees that carry many unlanded commits, large
primary drift, or multiple active OpenSpec changes.

The failure mode is operational rather than algorithmic: the tool advertises an automatic finish
path where human scoping or rebasing is still required.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- fail closed for stale or over-scoped task branches before replay starts
- keep ordinary one-change local task branches on the fast closeout path
- use branch-local evidence already available during audit instead of adding hosted state

**Non-Goals:**

- auto-rewriting stale task branches
- replacing existing integration or retirement helpers
- introducing a second closeout workflow

______________________________________________________________________

## Decisions

- Add explicit review guards to the shared audit classification path.
  The audit already computes landed state and divergence counts, so that is the correct place to
  decide whether a branch is still eligible for automatic closeout.
- Reuse the same classification inside `closeout_task_branch`.
  This keeps audit output and mutation behavior aligned; the command will not attempt replay for a
  branch that the audit already considers manual-review territory.
- Use simple local heuristics instead of a new policy file.
  Oversized unlanded commit stacks, strong primary drift, and multiple active OpenSpec changes are
  sufficient local evidence for this guard without adding new configuration overhead.

______________________________________________________________________

## Risks / Trade-offs

- Risk: some valid but unusually large task branches will now require manual review.
  Mitigation: the guard only affects unlanded branches and preserves the normal path for small clean
  task branches.
- Risk: heuristics could drift from operator expectations.
  Mitigation: surface the exact reason codes and commit-count context in the rejection path.

______________________________________________________________________

## Migration Plan

- add the shared review-guard heuristics in `task_closeout.py`
- extend task-closeout unit coverage for multi-change and high-divergence branches
- keep the live capability delta active until the guard lands on `dev`

______________________________________________________________________

## Open Questions

- None.
