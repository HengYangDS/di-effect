# Proposal: Harden task submission flow

## Why

The repository already enforces one local-first branch topology:

1. `task/*` is the execution branch;
1. `integration/dev` is the serialized local proof lane; and
1. `dev -> master` is the accepted integration and release path.

That topology becomes ambiguous once remote collaboration is introduced. Without an explicit
submission surface, contributors can publish the wrong branches (`task/*`, `integration/*`, or even
direct `dev` updates), which mixes three different meanings:

- local work in progress,
- local proof state, and
- shared accepted history.

The workflow needs one hardened remote candidate branch role so offline local closure and online
reviewed collaboration stay logically identical instead of drifting into two dialects.

______________________________________________________________________

## What Changes

- Keep `integrate_task_branch` as the local landing path for offline closure (`task/* -> dev -> master`).
- Add one tracked submit-branch export surface that replays `task/*` through `integration/dev`,
  materializes `submit/*`, and optionally pushes that candidate branch for remote review.
- Harden pre-push behavior so local-only `task/*` and `integration/*` branches are not published to
  remotes by accident.
- Extend hosted branch-promotion checks so merge requests must follow `submit/* -> dev -> master`
  instead of only guarding `dev -> master`.
- Update contributor and IDE workflow docs to define one unified state model for offline and online
  collaboration.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=task branch publication MUST separate local execution,
  local proof, remote candidate, and accepted integration branches; remote collaboration MUST use
  tracked `submit/*` candidate branches instead of publishing `task/*` or `integration/*`; local
  hooks and scripts MUST harden that contract so offline and online workflows share one branch
  lifecycle model; facet:lifecycle=execution,validation; facet:surface=cli,hook,docs;
  facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- [`packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_integration.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_integration.py)
- [`scripts/git/integrate_task_branch.py`](../../../../scripts/git/integrate_task_branch.py)
- [`scripts/git/export_submit_branch.py`](../../../../scripts/git/export_submit_branch.py)
- [`.githooks/pre-push`](../../../../.githooks/pre-push)
- [`tests/unit/di_effect_tooling/test_task_branch_integration.py`](../../../../tests/unit/di_effect_tooling/test_task_branch_integration.py)
- [`tests/unit/scripts/test_integrate_task_branch.py`](../../../../tests/unit/scripts/test_integrate_task_branch.py)
- [`tests/unit/scripts/test_export_submit_branch.py`](../../../../tests/unit/scripts/test_export_submit_branch.py)
- [`tests/unit/scripts/test_pre_push_hook.py`](../../../../tests/unit/scripts/test_pre_push_hook.py)
- [`docs/onboarding/contributing.md`](../../../../docs/onboarding/contributing.md)
- [`docs/guides/reference/ide-tooling.md`](../../../../docs/guides/reference/ide-tooling.md)
- [`docs/guides/reference/runbook-registry.md`](../../../../docs/guides/reference/runbook-registry.md)
- [`scripts/README.md`](../../../../scripts/README.md)
