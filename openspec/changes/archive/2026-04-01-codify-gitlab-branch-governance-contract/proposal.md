# Proposal: Codify GitLab branch governance contract

______________________________________________________________________

## Why

The branch lifecycle is already hardened in code and docs as
`task/* -> integration/* -> submit/* -> dev -> master`, but the GitLab admin baseline still lives
mostly as prose in contributor guidance. That leaves one gap: the remote-governance expectations are
described, but not encoded as a tracked, locally checkable contract.

The next hardening step is to make the GitLab governance baseline single-sourced in the repository
itself. That keeps local-first and hosted collaboration aligned without requiring live GitLab access
for ordinary development.

______________________________________________________________________

## What Changes

In scope:

- add one tracked GitLab branch-governance policy file as the canonical admin baseline
- add one package-owned policy helper that renders the human-facing baseline from that contract
- add one local contract check that verifies the GitLab governance policy stays aligned with the
  tracked branch-promotion model and contributor guidance

Out of scope:

- changing the branch lifecycle itself
- changing pre-push publication rules or hosted merge-request source/target enforcement
- calling GitLab APIs or requiring remote access during ordinary local closure

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=the GitLab admin baseline for the tracked collaboration path
  MUST be codified as a local contract that stays aligned with branch-promotion policy and the
  contributor-facing baseline guidance; facet:lifecycle=review,release; facet:surface=policy,docs

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/gitlab_branch_governance.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_branch_governance_policy.py`
  - `scripts/checks/check_gitlab_branch_governance_contract.py`
  - `docs/onboarding/contributing.md`
  - `tests/unit/di_effect_tooling/test_gitlab_branch_governance_policy.py`
  - `tests/unit/scripts/test_check_gitlab_branch_governance_contract.py`

- Interfaces, migrations, or operational risks:

  - low risk; the change codifies existing governance expectations and adds a local proof surface
