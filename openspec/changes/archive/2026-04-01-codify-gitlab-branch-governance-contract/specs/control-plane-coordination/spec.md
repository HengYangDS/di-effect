# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: GitLab Branch Governance Baseline Is Tracked Locally

The repository MUST codify the expected GitLab branch-governance baseline for the tracked
collaboration path as a local contract so hosted branch administration stays aligned with the
branch-promotion model even when ordinary development runs without remote access.

#### Scenario: local contract stays aligned with branch-promotion roles

- GIVEN the repository tracks branch-promotion roles for `task/*`, `integration/*`, `submit/*`,
  integration branches, and release branches
- WHEN the local GitLab branch-governance contract is validated
- THEN the local-only execution and proof roles MUST remain non-publishable remote targets
- AND `submit/*` MUST remain the only developer-publishable remote review surface
- AND tracked integration and release branches MUST remain governed by maintainer merge authority
  and required merge-request approval

#### Scenario: contributor-facing admin baseline stays in sync with the tracked contract

- GIVEN contributor guidance publishes one GitLab admin baseline block
- WHEN the local GitLab branch-governance contract check runs
- THEN that published baseline block MUST match the tracked contract rendering
- AND drift between policy and contributor guidance MUST fail closed
