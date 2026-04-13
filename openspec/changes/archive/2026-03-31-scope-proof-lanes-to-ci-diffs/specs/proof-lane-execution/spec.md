# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hosted Precommit And Raw Gitleaks Proof Lanes Stay Within The CI Diff Scope

Hosted `precommit` and raw `gitleaks` proof lanes MUST resolve provider base/head refs and restrict
their proof scope to the current CI diff instead of the whole repository.

#### Scenario: hosted precommit lanes build one changed-files manifest for the CI diff

- GIVEN a hosted GitHub or GitLab `precommit` job runs for a branch, pull request, or merge request
- WHEN the job resolves the provider base/head refs for that CI context
- THEN it MUST build one changed-files manifest from the resolved diff, falling back to the current
  commit when the base ref is unavailable
- AND it MUST run the repository scoped fast pre-commit entrypoint with that manifest instead of a
  whole-repository `pre_commit --all-files` lane

#### Scenario: hosted raw gitleaks lanes scan only the resolved commit range

- GIVEN a hosted GitHub or GitLab raw `gitleaks` binary scan runs for a branch, pull request, or
  merge request
- WHEN the job resolves the provider base/head refs for that CI context
- THEN the raw binary scan MUST use `--source . --log-opts` over the resolved commit range
- AND it MUST fall back to the current commit when the base ref is unavailable
- AND the lane MUST NOT fail only because of unrelated whole-repository baseline debt outside the
  resolved diff
