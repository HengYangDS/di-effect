---
id: CHG-20260401-harden-task-closeout-residue-stability
status: draft
owner: architecture-committee
date: 2026-04-01
summary: Make local-first task closeout resilient to stale prunable worktrees and repeated handoff cleanup.
links:
  spec: openspec/specs/control-plane-coordination/spec.md
---

# Harden Task Closeout Residue Stability

______________________________________________________________________

## Why

Local-first cleanup accumulated two concrete failure modes while retiring landed dirty task worktrees:

1. `git worktree list --porcelain` can retain `prunable` rows after a linked worktree directory is
   gone. The closeout audit treated those rows as active worktrees, which polluted backlog reports
   and could block ref deletion until a human manually repaired Git metadata.
1. Repeated dirty-task handoffs defaulted to appending a new `-handoff-<stamp>` suffix onto the
   full source branch name. When cleanup had to hand off a prior handoff branch, the result became
   `...-handoff-<old>-handoff-<new>`, which amplified noise and made the backlog harder to reason
   about.

Those two issues do not change the local-first workflow itself, but they do make closeout less
predictable precisely when the backlog is already in a degraded state.

______________________________________________________________________

## What Changes

In scope:

- Parse `prunable` metadata from `git worktree list --porcelain`.
- Treat prunable task-worktree rows as stale metadata rather than live active worktrees during
  closeout auditing.
- Prune stale worktree metadata before bootstrap, retirement, and ref-archive flows that mutate Git
  state.
- Collapse repeated terminal handoff suffixes when auto-generating the next dirty-task handoff
  branch name.
- Add targeted unit coverage for audit, closeout, worktree parsing, and handoff naming.

Out of scope:

- Replacing the local-first handoff flow with a different preservation mechanism.
- Auto-resolving dirty scope inside landed handoff worktrees.
- Changing unlanded `task/youtrack-runtime-convergence` handling.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first task closeout MUST treat prunable git worktree metadata as stale residue during audit/bootstrap/archive flows, and repeated dirty-task handoff naming MUST collapse prior terminal handoff stamps before generating the next default target branch; facet:lifecycle=implementation,archive; facet:surface=cli; facet:consumer=agent,human; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/worktree_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_archive.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree_retirement.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/integration_worktree.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/dirty_worktree_handoff.py`
  - `tests/unit/di_effect_tooling/test_worktree_runtime.py`
  - `tests/unit/di_effect_tooling/test_task_closeout.py`
  - `tests/unit/di_effect_tooling/test_dirty_worktree_handoff.py`

- Interfaces, migrations, or operational risks:

  - Cleanup flows now issue a best-effort `git worktree prune` before mutating closeout state.
  - Audit reports can classify stale deleted task worktrees from ref state instead of misreporting
    them as active clean or dirty worktrees.
  - Repeated handoff names remain stable and easier to correlate to the underlying task.
