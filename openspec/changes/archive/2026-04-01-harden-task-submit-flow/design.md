# Design: Harden task submission flow

## Context

The current local-first tooling already proves one important invariant: task work should replay
through a dedicated `integration/dev` worktree before the primary checkout moves. That is correct
for offline closure, but remote collaboration still lacks a first-class branch role for "ready to
review after local proof".

If operators publish `task/*`, they expose work-in-progress semantics. If operators publish
`integration/dev`, they expose a reusable local proof branch that should remain ephemeral and
resettable. If operators publish `dev`, they bypass the accepted-history boundary entirely.

The repository needs one submission branch role that is derived from local proof but distinct from
both task execution and accepted integration history.

---

## Decisions

1. Keep `integrate_task_branch` as the offline landing command. Its responsibility remains local
   closure: replay a finished task branch, fast-forward local `dev`, and optionally fast-forward
   local `master`.
1. Introduce `submit/*` as the only remote candidate branch role. A new export surface will replay
   the task into `integration/dev`, create or refresh `submit/<task>`, and optionally push that
   branch. Remote review will target `dev`.
1. `integration/dev` remains local-only. It stays the reusable proof lane and MUST NOT become the
   shared remote collaboration branch.
1. Hook hardening fails closed on the wrong publication surfaces. Pre-push will reject publication
   of `task/*` and `integration/*`, and will also reject direct pushes to protected integration or
   release branches unless an explicit break-glass override is present.
1. Hosted branch-promotion checks must enforce both remote promotion steps. Merge requests into
   integration branches such as `dev` must come from `submit/*`. Merge requests into release
   branches such as `master` must come from tracked integration branches such as `dev`.
1. Remote availability changes only the authority boundary, not the state model. Offline closure
   stays `task/* -> integration/dev -> dev -> master`. Online collaboration becomes
   `task/* -> integration/dev -> submit/* -> dev -> master`.

---

## Verification

- `openspec validate --changes`
- `di-effect test run --pytest-args
  "tests/unit/di_effect_tooling/repo/task_branch/integration/test_workflow.py -q --no-cov"`
- `di-effect test run --pytest-args
  "tests/unit/di_effect_tooling/repo/task_branch/cli/test_integrate_task_branch.py -q --no-cov"`
- `di-effect test run --pytest-args
  "tests/unit/di_effect_tooling/repo/task_branch/cli/test_export_submit_branch.py -q --no-cov"`
- `di-effect test run --pytest-args "tests/unit/di_effect_tooling/repo/ -q --no-cov"`
