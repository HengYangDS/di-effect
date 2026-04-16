# CI Contract Delta

## ADDED Requirements

### Requirement: Local and hosted fast CI share one bootstrap contract

The fast CI contract MUST install the same required Python/runtime tooling before quality gates run, regardless of whether the gate is invoked directly or through the local GitLab emulator.

#### Scenario: GitLab emulator bootstrap matches primary fast CI bootstrap

- **WHEN** the local GitLab emulator runs the `ci_fast` job in a clean Python container
- **THEN** it installs the canonical fast-gate Python requirements before `scripts.run.run_ci_pipeline --mode fast`
- **AND** the job does not fail during early imports because required runtime packages are missing

### Requirement: GitLab validator backend selection is environment-resilient

GitLab CI validation MUST prefer a working backend and avoid selecting `glab` when host configuration drift makes that backend unusable for the current repository.

#### Scenario: `GITLAB_HOST` mismatches the repo remote host

- **GIVEN** `GITLAB_HOST` does not match the repository's configured remote host for GitLab validation
- **WHEN** the validator backend is `auto`
- **THEN** `glab` is treated as unusable for this run
- **AND** validation falls back to another available backend instead of failing with a spurious hosted-auth error
