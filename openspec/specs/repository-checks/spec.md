# repository-checks Specification

## Purpose

Define what the repository's own check sessions enforce relative to the proof's gates, so that a
change that passes the local checks is not refused by a gate for a rule the repository had silenced.

## Requirements

### Requirement: Local checks do not silence a rule a proof gate enforces

The repository's configuration of a check tool SHALL NOT ignore a rule that a proof gate enforces
with the same tool. A file that the gate refuses for such a rule MUST also be reported by the
repository's own session of that tool.

#### Scenario: An overlong line is reported locally

- **WHEN** a Python line is longer than 100 characters, also inside a string, and the repository's
  lint session runs
- **THEN** it reports the line as too long, as the proof's static gate does
- Acceptance: tests/unit/repository/test_repository_checks.py::test_the_repository_lint_reports_an_overlong_line

### Requirement: The proof runs the declared environment setup

The full proof MUST render the repository's declared environment setup, the task both CI
pipelines run before the proof, and MUST fail when that task does not render. A declaration the
pipelines cannot start MUST NOT reach them with a passing proof.

#### Scenario: the declared setup is rendered by the proof

- GIVEN a checkout whose declared environment setup task is present
- WHEN the full proof runs
- THEN it renders that task and reports the gate's outcome from the render's exit code
- Acceptance: tests/unit/repository/test_repository_checks.py::test_the_declared_setup_is_the_task_the_pipelines_run

#### Scenario: a setup that cannot render fails the proof

- GIVEN a declared environment setup task that does not render
- WHEN the full proof runs
- THEN that gate MUST fail and the proof MUST NOT report itself as proven
- Acceptance: tests/unit/repository/test_repository_checks.py::test_a_setup_that_cannot_render_fails

### Requirement: The proof runs the DuckLake acceptance

The full proof MUST run the repository's DuckLake acceptance, the two-process write conflict
included, against a catalog and a data directory the check creates itself, and MUST fail when that
acceptance fails.

#### Scenario: the proof runs the acceptance against a catalog it creates

- GIVEN a DuckLake acceptance that runs only when a catalog and a data directory are named
- WHEN the full proof runs
- THEN it creates both, names them to the acceptance, and reports the gate's outcome from the
  acceptance's exit code
- Acceptance: tests/unit/repository/test_repository_checks.py::test_the_acceptance_creates_the_catalog_it_runs_against

#### Scenario: a broken write-conflict obligation fails the proof

- GIVEN a DuckLake write path that no longer refuses a conflicting concurrent update
- WHEN the full proof runs
- THEN the acceptance fails and the proof MUST NOT report itself as proven
- Acceptance: tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused
