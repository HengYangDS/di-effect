# Tasks: Harden review branch publication guard

______________________________________________________________________

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the current pre-push guard still permits review-branch publication from arbitrary
  local branches.

______________________________________________________________________

## Implementation

- [x] 1.1 Resolve `HEAD` to the active local branch before pre-push publication policy checks run.
- [x] 1.2 Require remote `submit/*` publication to originate from local `submit/*` branches and
  reject repurposing local review branches onto non-review remote refs.
- [x] 1.3 Update the operator-facing hook note in `docs/onboarding/contributing.md`.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m pytest --no-cov tests/unit/scripts/test_pre_push_hook.py tests/unit/scripts/test_check_branch_promotion_policy.py`.
- [x] 2.2 Commit through the pre-commit gate and integrate the task worktree through `integration/dev`.
