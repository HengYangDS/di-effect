# Tasks: Audit forbidden remote branch publication residue

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-02

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the repository already blocks new publication of `task/*` and `integration/*`, so
  the required slice is residue audit rather than another push blocker.

---

## Implementation

- [x] 1.1 Add one package-owned audit helper under `di_effect_tooling.repo.branch_promotion`.
- [x] 1.2 Add one thin `scripts.git.audit.audit_forbidden_remote_branches` entrypoint with JSON
  report and `--strict` support.
- [x] 1.3 Update script inventory and runbook docs for the new local audit command.

---

## Validation

- [x] 2.1 Run

  ```shell
  di-effect test run --pytest-args "--no-cov tests/unit/di_effect_tooling/branch_promotion/test_remote_audit.py tests/unit/di_effect_tooling/repo/branch_promotion/cli/test_audit_forbidden_remote_branches.py"
  ```

- [x] 2.2 Run

  ```shell
  di-effect repo check quality ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/remote_audit.py packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/audit_forbidden_remote_branches.py tests/unit/di_effect_tooling/branch_promotion/test_remote_audit.py tests/unit/di_effect_tooling/repo/branch_promotion/cli/test_audit_forbidden_remote_branches.py
  ```

- [x] 2.3 Run the new audit entrypoint locally against the repository to confirm it surfaces any
  forbidden remote residue without mutating refs.
