# Tasks: Unify branch promotion policy rules

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the current local `pre-push` guard and hosted branch-promotion check still keep
  separate rule evaluators.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one shared branch-promotion evaluator under `di_effect_tooling.repo`.
- [x] 1.2 Route `.githooks/pre-push` through the shared evaluator while preserving payload parsing
  and `HEAD` resolution in the hook entrypoint.
- [x] 1.3 Route `scripts/checks/check_branch_promotion_policy.py` through the shared evaluator while
  preserving provider env parsing and report rendering in the script entrypoint.
- [x] 1.4 Add focused unit coverage for the shared evaluator and thin-call-site delegation.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m pytest --no-cov tests/unit/di_effect_tooling/branch_promotion/test_evaluator.py tests/unit/scripts/test_pre_push_hook.py tests/unit/scripts/test_check_branch_promotion_policy.py`.
- [x] 2.2 Run `python -m ruff check .githooks/pre-push scripts/checks/check_branch_promotion_policy.py packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/evaluator.py tests/unit/di_effect_tooling/branch_promotion/test_evaluator.py tests/unit/scripts/test_pre_push_hook.py tests/unit/scripts/test_check_branch_promotion_policy.py`, `openspec validate unify-branch-promotion-policy-rules --strict`, and `git diff --check`.
- [x] 2.3 Integrate through `integration/dev`, archive the OpenSpec change, and retire the task worktree.
