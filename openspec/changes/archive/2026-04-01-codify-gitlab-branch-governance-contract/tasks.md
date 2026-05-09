# Tasks: Codify GitLab branch governance contract

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the current GitLab admin baseline is still primarily prose in contributor docs
  rather than a tracked local contract.

---

## Implementation

- [x] 1.1 Add one tracked GitLab branch-governance policy file and package helper module.
- [x] 1.2 Add one local contract check that validates governance policy alignment with the branch
  promotion model.
- [x] 1.3 Render the contributor-facing GitLab admin baseline block from that tracked policy and
  wire the checked block into `docs/onboarding/contributing.md`.
- [x] 1.4 Add focused unit coverage for policy loading, rendering, and contract validation.

---

## Validation

- [x] 2.1 Run
  `di-effect test run --pytest-args "--no-cov
  tests/unit/di_effect_tooling/test_gitlab_branch_governance_policy.py
  tests/unit/di_effect_tooling/repo/test_gitlab_branch_governance_policy.py"`.
- [x] 2.2 Run

  ```shell
  di-effect repo check quality ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_branch_governance_policy.py packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/gitlab_governance.py tests/unit/di_effect_tooling/test_gitlab_branch_governance_policy.py tests/unit/di_effect_tooling/repo/test_gitlab_branch_governance_policy.py
  ```

  `openspec validate codify-gitlab-branch-governance-contract --strict`, and `git diff --check`.

- [x] 2.3 Integrate through `integration/dev`, archive the OpenSpec change, and retire the task
  worktree.
