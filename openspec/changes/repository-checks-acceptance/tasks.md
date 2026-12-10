# Tasks

## 1. The tests that falsify each scenario

- [x] 1.1 Write `tests/unit/repository/test_repository_checks.py` with helpers that read the proof's
      gates, the repository's Ruff configuration and the DuckLake session's source.
- [x] 1.2 `test_the_repository_lint_reports_an_overlong_line` runs `ruff` over a temporary module
      whose line exceeds 100 characters inside a string, and asserts the report names the line.
- [x] 1.3 `test_the_lint_rules_the_gate_enforces_are_not_ignored` asserts that no rule the proof's
      static gate selects sits in the repository's ignore list.
- [x] 1.4 `test_the_declared_setup_is_the_task_the_pipelines_run` asserts the gate's command renders
      the declared task, and that the render succeeds on this tree.
- [x] 1.5 `test_a_setup_that_cannot_render_fails` runs `mise run --dry-run` over a task that cannot
      render and asserts a non-zero exit.
- [x] 1.6 `test_the_acceptance_creates_the_catalog_it_runs_against` asserts the DuckLake gate names
      the session, and that the session creates the catalog and data directory it names.
- [x] 1.7 Bind the write-conflict scenario to
      `tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused`.

## 2. The binding

- [x] 2.1 Add `- Acceptance:` to all five scenarios in the capability delta.
- [x] 2.2 Add `repository-checks` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## 3. Verification

- [x] 3.1 Confirmed by mutation: silencing `E501` fails both lint tests, naming an absent
task in the gate fails the setup test, and renaming the catalog key in the session fails the
acceptance test. The cannot-render test is a fixture that is broken by construction.
- [x] 3.2 `openspec validate repository-checks-acceptance --strict`.
