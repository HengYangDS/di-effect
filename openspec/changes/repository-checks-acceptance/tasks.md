# Tasks

## 1. The tests that falsify each scenario

- [x] 1.1 Write `tests/unit/repository/test_repository_checks.py`, reading the proof's gates through
      `test_proof_gates._proof` and the sessions through `ast`.
- [x] 1.2 `test_the_repository_lint_reports_an_overlong_line` runs the locked Ruff over a
      101-character line placed in the test tree, and asserts the `lint` session runs `ruff check`
      with the repository's configuration.
- [x] 1.3 `test_the_lint_rules_the_gate_enforces_are_not_ignored` asserts the line length is 100 and
      that no top-level or per-file ignore belongs to the gate's rule families, preview-only rules
      excepted.
- [x] 1.4 `test_the_declared_setup_is_the_task_the_pipelines_run` reads the gate's command, asserts
      both pipelines run that task, and renders it on this tree.
- [x] 1.5 `test_a_setup_that_cannot_render_fails` renders a task of the gate's name whose script
      cannot render, and asserts a non-zero exit naming the render.
- [x] 1.6 `test_the_acceptance_creates_the_catalog_it_runs_against` parses the DuckLake session and
      asserts it creates the data directory it names, before the one run it names the catalog to.
- [x] 1.7 Bind the write-conflict scenario to
      `tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused`.

## 2. The repair and the binding

- [x] 2.1 Remove the fourteen gate-enforced rules from the Ruff per-file ignores.
- [x] 2.2 Add `ruff==0.17.6` to the `test` group and lock it.
- [x] 2.3 Add `- Acceptance:` to all five scenarios in the capability delta.
- [x] 2.4 Add `repository-checks` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## 3. Verification

- [x] 3.1 Each test fails on the mutation the review named; see the lane's commit history.
- [x] 3.2 `openspec validate repository-checks-acceptance --strict`.

## 4. The review's findings

An independent review read the whole Change before the archive: nine findings, three blocking.

- 1 (blocking) Ruff was not on the behaviour gate's PATH, so the proof could not pass. Answered:
  `ruff==0.17.6` joins the `test` group and the tests call `python -m ruff`.
- 2 (blocking) The cannot-render test named a task that did not exist, and renaming the gate left it
  green. Answered: it reads the gate's task name and renders a task of that name that cannot render.
- 3 (blocking) Task 1.3 named a test that did not exist, and fourteen gate-enforced rules were
  silenced in the per-file ignores. Answered: the test exists and the fourteen ignores are removed.
- 4 (advisory) The DuckLake test was a text search. Answered: it parses the session and checks the
  directory, the order and the shared root.
- 5 (advisory) The overlong-line test ran outside the tree and not through the session. Answered:
  the fixture path sits in the test tree and the test reads the `lint` session.
- 6 (advisory) The pipelines were not read. Answered: the setup test reads both.
- 7 (advisory) The subprocess timeout exceeded the suite's. Answered: 60 seconds.
- 8 (advisory) The tasks were not Prettier-formatted and held execution history. Answered here.
- 9 (advisory) The module re-derived the gate reader and over-claimed what it read. Answered: it
  reuses `test_proof_gates._proof`, and D3 names the one restated fact and why.
