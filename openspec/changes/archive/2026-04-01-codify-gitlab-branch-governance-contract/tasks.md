# Tasks: Codify GitLab branch governance contract

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the current GitLab admin baseline is still primarily prose in contributor docs
  rather than a tracked local contract.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one tracked GitLab branch-governance policy file and package helper module.
- [x] 1.2 Add one local contract check that validates governance policy alignment with the branch
  promotion model.
- [x] 1.3 Render the contributor-facing GitLab admin baseline block from that tracked policy and
  wire the checked block into `docs/onboarding/contributing.md`.
- [x] 1.4 Add focused unit coverage for policy loading, rendering, and contract validation.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m pytest --no-cov tests/unit/di_effect_tooling/test_gitlab_branch_governance_policy.py tests/unit/scripts/test_check_gitlab_branch_governance_contract.py`.
- [x] 2.2 Run `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_branch_governance_policy.py scripts/checks/check_gitlab_branch_governance_contract.py tests/unit/di_effect_tooling/test_gitlab_branch_governance_policy.py tests/unit/scripts/test_check_gitlab_branch_governance_contract.py`, `openspec validate codify-gitlab-branch-governance-contract --strict`, and `git diff --check`.
- [x] 2.3 Integrate through `integration/dev`, archive the OpenSpec change, and retire the task worktree.
