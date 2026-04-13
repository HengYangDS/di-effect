# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hosted Hook-Backed Proof Lanes Bootstrap Pre-Commit Explicitly

Hosted proof lanes that invoke `python -m pre_commit` MUST install the `pre-commit` package in the
job runtime before those hook-backed commands execute.

#### Scenario: hosted GitHub hook-backed proof lanes install pre-commit first

- GIVEN hosted GitHub `gitleaks` or `precommit` jobs run on a fresh runner
- WHEN the job prepares the hook-backed proof commands
- THEN it MUST install `pre-commit` explicitly before invoking `python -m pre_commit`
- AND the lane MUST NOT rely only on transitive dependency presence from the base environment

#### Scenario: hosted GitLab hook-backed proof lanes install pre-commit first

- GIVEN hosted GitLab `gitleaks` or `precommit` jobs run on a slim Linux image
- WHEN the job prepares the hook-backed proof commands
- THEN it MUST install `pre-commit` explicitly before invoking `python -m pre_commit`
- AND the install MUST remain scoped to the hosted runner environment

### Requirement: Pipeline-Spec Proof Checks Bootstrap Repo Imports Before Reporting

Pipeline-spec validation entrypoints MUST finish repository bootstrap before importing repo-local
reporting helpers that depend on repository Python path setup.

#### Scenario: direct file-path execution defers reporting imports until after bootstrap

- GIVEN `scripts/checks/check_pipeline_specs.py` is loaded directly from its file path in a Python
  process without repository `PYTHONPATH`
- WHEN the module later runs its validation entrypoint
- THEN repository bootstrap MUST complete before repo-local reporting helpers are imported
- AND the module MUST remain loadable without import-time repository path failures
