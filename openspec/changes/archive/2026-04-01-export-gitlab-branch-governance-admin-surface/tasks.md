# Tasks: Export GitLab branch-governance admin surface

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the repository has a tracked GitLab governance contract and docs/check sync, but
  no local export surface for operator-facing admin material.

---

## Implementation

- [x] 1.1 Extend the GitLab governance helper with one JSON-serializable payload builder and one
  operator-checklist renderer.
- [x] 1.2 Add one local export command that emits Markdown or JSON from the tracked contract.
- [x] 1.3 Update contributor guidance to surface the local export command.
- [x] 1.4 Add focused unit coverage for the new payload builder, checklist rendering, and export
  command.

---

## Validation

- [x] 2.1 Run

  ```shell
  di-effect test run --pytest-args "--no-cov tests/unit/di_effect_tooling/test_gitlab_branch_governance_policy.py tests/unit/di_effect_tooling/repo/test_gitlab_branch_governance_policy.py tests/unit/di_effect_tooling/repo/policy/checks/governance/gitlab/cli/test_branch_admin.py"
  ```

- [x] 2.2 Run

  ```shell
  di-effect repo check quality ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_branch_governance_policy.py packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/gitlab/cli/branch_admin.py tests/unit/di_effect_tooling/test_gitlab_branch_governance_policy.py tests/unit/di_effect_tooling/repo/test_gitlab_branch_governance_policy.py tests/unit/di_effect_tooling/repo/policy/checks/governance/gitlab/cli/test_branch_admin.py
  ```

  `openspec validate export-gitlab-branch-governance-admin-surface --strict`, and
  `git diff --check`.

- [x] 2.3 Integrate through `integration/dev`, archive the OpenSpec change, and retire the task
  worktree.
