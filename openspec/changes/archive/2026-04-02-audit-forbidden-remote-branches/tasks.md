# Tasks: Audit forbidden remote branch publication residue

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the repository already blocks new publication of `task/*` and `integration/*`, so
  the required slice is residue audit rather than another push blocker.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one package-owned audit helper under `di_effect_tooling.repo.branch_promotion`.
- [x] 1.2 Add one thin `scripts.git.audit_forbidden_remote_branches` entrypoint with JSON report and
  `--strict` support.
- [x] 1.3 Update script inventory and runbook docs for the new local audit command.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m pytest --no-cov tests/unit/di_effect_tooling/branch_promotion/test_remote_audit.py tests/unit/scripts/test_audit_forbidden_remote_branches.py`.
- [x] 2.2 Run `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/remote_audit.py scripts/git/audit_forbidden_remote_branches.py tests/unit/di_effect_tooling/branch_promotion/test_remote_audit.py tests/unit/scripts/test_audit_forbidden_remote_branches.py`.
- [x] 2.3 Run the new audit entrypoint locally against the repository to confirm it surfaces any
  forbidden remote residue without mutating refs.
