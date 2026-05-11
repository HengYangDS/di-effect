# Proposal: Harden task worktree retirement cleanup

## Why

The repository already hardens task creation, local integration, submit export, and ref-only archive
cleanup. The remaining gap is the final local-first closeout step after a task has landed: operators
still have to manually remove the linked task worktree and then remember to archive or delete the
local `task/*` ref separately.

That split invites residue and inconsistency:

- clean landed task worktrees stay around longer than necessary,
- local refs are preserved or deleted ad hoc instead of through one guarded flow, and
- operators can accidentally attempt cleanup from the task worktree itself or before the task is
  actually merged into `dev`.

The workflow needs one explicit retirement surface so landed-task cleanup is as deterministic as the
rest of the local-first branch lifecycle.

---

## What Changes

- Add one tracked `retire_task_worktree` cleanup surface that removes a clean landed linked task
  worktree and archives the backing local `task/*` ref in one guarded step.
- Fail closed when the linked task worktree is dirty, when the task branch is not yet merged into
  the expected primary integration branch, or when the operator tries to retire the current checkout
  from inside that task worktree.
- Update contributor, IDE, and runbook docs so post-landing local cleanup prefers the new retire
  command and keeps `archive_task_branch_refs` as the ref-only fallback.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=landed task cleanup MUST remove only clean linked task
  worktrees, MUST preserve off-repo recovery for the backing local `task/*` ref, and MUST fail
  closed on dirty, unmerged, or self-retiring cleanup attempts; facet:lifecycle=cleanup,recovery;
  facet:surface=cli,docs; facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/retirement.py`
  ([source][ref-1])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/worktree` `retire.py`
  ([source][ref-2])
- [`tests/unit/di_effect_tooling/repo/task_worktree/test_retirement.py`][ref-3]
- `tests/unit/di_effect_tooling/repo/task_worktree/cli/test_retire_task_worktree.py`
  ([source][ref-4])
- [`docs/onboarding/contributing.md`](../../../../docs/onboarding/contributing.md)
- [`docs/guides/reference/ide-tooling.md`][ref-5]
- [`docs/guides/reference/runbook-registry.md`][ref-6]
- [`docs/guides/reference/runbook-registry.md`][ref-7]

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/retirement.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/worktree/retire.py
[ref-3]: ../../../../tests/unit/di_effect_tooling/repo/task_worktree/test_retirement.py
[ref-4]: ../../../../tests/unit/di_effect_tooling/repo/task_worktree/cli/test_retire_task_worktree.py
[ref-5]: ../../../../docs/guides/reference/ide-tooling.md
[ref-6]: ../../../../docs/guides/reference/runbook-registry.md
[ref-7]: ../../../../docs/guides/reference/runbook-registry.md
