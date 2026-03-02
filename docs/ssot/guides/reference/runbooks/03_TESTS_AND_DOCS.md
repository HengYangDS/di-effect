# Runbook: Tests + Docs + Quality

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbooks Index](../README.md)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## Tests

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-10  | `python -m scripts.run.run_tests`                                   | Default unit + integration run          | `var/reports/tests/`               | Emits `summary.json` + `summary.md`; pass extra pytest args after `--pytest-args`; add `--evidence-tag <tag>` for `var/evidence/<tag>/run-tests.log`.                                                                                                                            |
| RUN-11  | `python -m scripts.run.run_tests --fast`                            | Fast iteration (no coverage, maxfail=1) | `var/reports/tests/`               | Caps failures; disables coverage.                                                                                                                                                                                                                                                |
| RUN-11B | `python -m pytest -o addopts= --import-mode=importlib <path>`       | Focused pytest run without coverage     | stdout                             | Overrides repo `addopts` (coverage + fail-under) for quick local checks; keep for local iteration only.                                                                                                                                                                          |
| RUN-12  | `python -m scripts.run.run_changed_tests`                           | Diff-based selection                    | `var/reports/tests/`               | Uses `DI_EFFECT_DIFF_BASE` or `origin/master`; honors `.config/ci/test-impact-map.toml` when present; add `--evidence-tag <tag>` for `changed-tests.log` + nested test evidence.                                                                                                 |
| RUN-13  | `python -m scripts.run.run_matrix_tests`                            | Multi-Python matrix                     | `var/reports/tests/matrix/`        | Auto-discovers user-level conda envs (under `~/.conda/envs`); honors `di-effect-core` `requires-python`; set `DI_EFFECT_MATRIX_SYSTEM_CONDA=1` to include system conda roots; use `--envlist py312,py313` to limit; add `--evidence-tag <tag>` for `matrix-tests.log` + summary. |
| RUN-13A | `python -m scripts.run.run_matrix_tests --envlist py36,py37 --fast` | Py36/py37 smoke matrix                  | `var/reports/tests/matrix/`        | Fast mode uses no coverage + no report; add `--envlist` to override and `--evidence-tag <tag>` for `matrix-tests.log` + summary.                                                                                                                                                 |
| RUN-14  | `python -m scripts.run.run_mutation_tests`                          | Mutation tests (opt-in)                 | stdout                             | Requires `mutmut`; add `--evidence-tag <tag>` for `var/evidence/<tag>/mutation-tests.log`.                                                                                                                                                                                       |
| RUN-15  | `python -m scripts.run.run_tests --allure --allure-single-file`     | Tests + Allure report                   | `var/reports/tests/allure-report/` | Writes single-file `index.html`.                                                                                                                                                                                                                                                 |

---

## Docs + Publishing

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-16 | `python -m scripts.run.run_docs`                                                               | Build docs site | `var/artifacts/docs/html/`      | Wraps Sphinx; install toolchain with `python -m pip install -e "packages/di-effect-core[docs]"`. |
| RUN-17 | `python -m scripts.run.run_docs --builder linkcheck --output-dir var/artifacts/docs/linkcheck` | Docs link check | `var/artifacts/docs/linkcheck/` | Writes `output.txt` under the output dir.                                                        |

---

## Code Quality (Local)

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-90  | `python -m scripts.run.run_mypy`                                                                                                             | Type check (mypy)                                                 | stdout                                         | Uses `pyproject.toml` config (Python 3.6 target); supports `DI_EFFECT_MYPY_PYTHON`, `DI_EFFECT_MYPY_DAEMON`, and `--daemon/--no-daemon`.                                                                                      |
| RUN-91  | `python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py`                                               | Repo lint (ruff)                                                  | stdout                                         | Requires Python 3.7+.                                                                                                                                                                                                         |
| RUN-92  | `python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py`                                      | Repo format check (ruff)                                          | stdout                                         | Requires Python 3.7+. Use `python -m ruff format ...` to auto-format.                                                                                                                                                         |
| RUN-94  | `python -m scripts.run.run_tests --pytest-args "--cov=packages/di-effect-core/src --cov-report=html"`                                        | Core coverage report                                              | `var/reports/tests/`                           | Produces `htmlcov/` under `var/reports/tests/`.                                                                                                                                                                               |
| RUN-95  | `python -m scripts.checks.check_module_layout`                                                                                               | Module layout lint (docstring/import/`__all__`/ordering/dividers) | stdout                                         | Best-effort scan for packages/, tests/, scripts/, tools/, examples/. Enforces top-level docstrings for scripts/tools/examples. RUN-01 uses changed-only by default; set `DI_EFFECT_MODULE_LAYOUT_FULL=1` to force full scans. |
| RUN-99  | `python -m scripts.run.run_vale --include-ssot`                                                                                              | Docs prose lint (vale)                                            | stdout                                         | Uses `.config/lint/prose/vale.ini`; requires Vale CLI; add `--changed-only` + `--base/--head` to lint only changed docs.                                                                                                      |
| RUN-100 | `python -m scripts.run.run_vale --include-ssot --refresh-baseline`                                                                           | Refresh Vale baseline                                             | `rules/lint/baselines/vale-baseline.json`      | Cadence: monthly or after large doc edits; shrink baseline each cycle.                                                                                                                                                        |
| RUN-101 | `python -m pydoclint.main --config pyproject.toml --baseline rules/lint/baselines/pydoclint-baseline.json --generate-baseline true packages` | Refresh pydoclint baseline                                        | `rules/lint/baselines/pydoclint-baseline.json` | Cadence: monthly or after docstring refactors; reduce baseline steadily.                                                                                                                                                      |
