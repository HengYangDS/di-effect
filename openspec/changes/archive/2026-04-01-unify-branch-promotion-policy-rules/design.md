# Design: Unify branch promotion policy rules

______________________________________________________________________

## Context

The repository now has a stable local-first branch model, but branch-role enforcement still exists
in two places:

- `.githooks/pre-push` evaluates local publication intent from git push payloads
- `scripts/checks/check_branch_promotion_policy.py` evaluates hosted merge-request and pull-request
  promotion paths

The shared policy constants already live in `di_effect_tooling.repo.branch_promotion.policy`, but
the decision logic is still duplicated at the call sites.

______________________________________________________________________

## Decision

Add one pure helper module under `di_effect_tooling.repo` that owns branch-promotion rule
evaluation.

The helper will expose two narrow surfaces:

- hosted promotion evaluation for `source -> target` review and release paths
- local publication evaluation for `local -> remote` push ref mappings

The helper stays pure and side-effect free. Callers keep their own boundary-specific parsing:

- `.githooks/pre-push` still owns stdin parsing, `HEAD` resolution, and override env handling
- `check_branch_promotion_policy.py` still owns GitHub/GitLab CI env resolution and report
  rendering

______________________________________________________________________

## Consequences

- branch-role rules become single-sourced for both local and hosted enforcement
- future hardening lands in one evaluator first, then thin caller-specific adapters
- hook-side loading remains worktree-local through `_hook_repo_loaders`, so the active checkout
  still defines the canonical helper implementation

______________________________________________________________________

## Validation Plan

- run focused unit tests for the new evaluator and the two caller entrypoints
- run Ruff on touched Python surfaces
- validate the active OpenSpec change
- run `git diff --check` before local integration
