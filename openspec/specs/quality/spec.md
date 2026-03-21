# Quality Specification

## Purpose

Quality gates, testing standards, and CI enforcement contracts for the monorepo.

## Requirements

### Requirement: Test Coverage Threshold

The test suite MUST maintain a minimum coverage percentage as defined in
`pyproject.toml` `[tool.coverage.report] fail_under`.

#### Scenario: Coverage regression

- GIVEN the current coverage is at or above the threshold
- WHEN a pull request reduces coverage below the threshold
- THEN the CI pipeline MUST fail

### Requirement: Pre-commit Gate

All committed files MUST pass the pre-commit hook chain before being accepted.

#### Scenario: Format violation

- GIVEN a Python file with trailing whitespace
- WHEN the developer runs `git commit`
- THEN the pre-commit hook rejects the commit
- AND the violation is reported with file and line number

### Requirement: Documentation Build

The Sphinx documentation site MUST build without errors.

#### Scenario: Broken cross-reference

- GIVEN a documentation file with an invalid internal link
- WHEN `sphinx-build` runs with `-W` (warnings as errors)
- THEN the build fails with a clear error message

### Requirement: Script Testing

Every script under `scripts/checks/` and `scripts/run/` that is used in CI
SHOULD have a corresponding test under `tests/unit/scripts/`.

#### Scenario: Untested gate script

- GIVEN a new script added to `scripts/checks/`
- WHEN the script inventory check runs
- THEN a warning is emitted if no matching test file exists
