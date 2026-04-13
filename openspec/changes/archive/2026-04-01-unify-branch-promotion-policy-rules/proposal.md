# Proposal: Unify branch promotion policy rules

______________________________________________________________________

## Why

The local-first collaboration model now relies on two enforcement surfaces: the local `pre-push`
guard and the hosted branch-promotion check. Both surfaces implement the same branch-role model,
but today they still carry separate rule logic.

That duplication is now the weak point. Every hardening pass must update two evaluators and keep
their edge cases aligned. The branch lifecycle is already fixed as
`task/* -> integration/* -> submit/* -> dev -> master`; the next step is to make the rule engine
single-sourced so local and hosted enforcement cannot drift.

______________________________________________________________________

## What Changes

In scope:

- introduce one package-owned branch-promotion evaluator for shared branch-role decisions
- route `.githooks/pre-push` and `scripts/checks/check_branch_promotion_policy.py` through that
  shared evaluator
- add focused tests that prove the local push guard and hosted promotion check stay aligned

Out of scope:

- changing the branch lifecycle, review topology, or break-glass override semantics
- changing task replay, submit export, retirement, or GitLab branch protection policy
- introducing new remote automation or new operator-facing workflow steps

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local branch publication and reviewed promotion checks MUST
  derive branch-role decisions from one canonical evaluator so the tracked lifecycle
  `task/* -> integration/* -> submit/* -> dev -> master` stays logically consistent across local
  hooks and hosted review enforcement; facet:lifecycle=execution,review; facet:surface=hook,ci
- `runtime-boundary-loading`: change=hook and script entrypoints that enforce branch-promotion
  rules MUST delegate to one package-owned canonical evaluator under `di_effect_tooling.repo`
  instead of duplicating branch-role logic inline; facet:surface=hook_loader,scripts

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/evaluator.py`
  - `.githooks/_hook_repo_loaders.py`
  - `.githooks/pre-push`
  - `scripts/checks/check_branch_promotion_policy.py`
  - `tests/unit/di_effect_tooling/branch_promotion/test_evaluator.py`
  - `tests/unit/scripts/test_pre_push_hook.py`
  - `tests/unit/scripts/test_check_branch_promotion_policy.py`

- Interfaces, migrations, or operational risks:

  - low risk; operator-visible branch policy remains the same, but local and hosted enforcement now
    share one implementation surface
