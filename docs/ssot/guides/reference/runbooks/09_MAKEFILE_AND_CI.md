# Runbook: Makefile + CI

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbooks Index](../README.md)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## Makefile Shortcuts

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-70  | `make policy`            | Makefile policy gate                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01.                                                                                                                                                                              |
| RUN-71  | `make test`              | Makefile test suite                 | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-10.                                                                                                                                                                              |
| RUN-71A | `make test-changed`      | Diff-based test selection           | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 (changed tests).                                                                                                                                                              |
| RUN-71B | `make test-changed-fast` | Diff-based test selection (fast)    | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 with `--fast`.                                                                                                                                                                |
| RUN-72  | `make lock`              | Regenerate all lockfiles            | `.config/requirements/requirements-dev.lock`, `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock` | Uses uv with a pinned Python version; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                                   |
| RUN-73  | `make lock-optional`     | Generate optional lockfiles         | `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock`                                               | Runs pydantic splits + pydantic2 profiles; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                              |
| RUN-74  | `make docs`              | Build docs site                     | `var/artifacts/docs/html/`                                                                                                                                                                                                                                                                                                                                                                                                                                     | Wraps RUN-16 (Sphinx).                                                                                                                                                                     |
| RUN-74A | `make doc-checks-fast`   | Fast doc checks on changed Markdown | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps `scripts.run.run_doc_checks_fast` with git diff defaults.                                                                                                                            |
| RUN-74B | `make precommit-fast`    | Pre-commit on staged files          | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs pre-commit without `--all-files` (use RUN-96 before release).                                                                                                                         |
| RUN-75  | `make check`             | Makefile policy + lint + tests      | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01 + RUN-90..92 + RUN-10.                                                                                                                                                        |
| RUN-76  | `make lint`              | Makefile lint + format + type check | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Ruff format/check + mypy (RUN-90..92).                                                                                                                                                     |
| RUN-77  | `make format`            | Auto-format via Ruff                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Use before lint.                                                                                                                                                                           |
| RUN-78  | `make format-check`      | Ruff format check                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-92.                                                                                                                                                                      |
| RUN-79  | `make type-check`        | Mypy type check                     | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90.                                                                                                                                                                      |
| RUN-81  | `make ide-check`         | IDE settings sync check             | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to SSOT-29.                                                                                                                                                                     |
| RUN-82  | `make ide-sync`          | Sync IDE settings                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Updates the tracked template.                                                                                                                                                              |
| RUN-83  | `make ide-apply`         | Apply IDE template locally          | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Preferred cross-platform: `python -m scripts.run.run_ide_apply` (wraps `sync_ide_settings.py`; supports `--ruff-mode`, `--ruff-path`, `--mypy-path`, `--run-on-save`, `--no-run-on-save`). |

---

## Packaging + CI

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-93 | `python -m pre_commit install`         | Install pre-commit hooks         | `.git/hooks/`    | Requires ENV-19.                       |
| RUN-96 | `python -m pre_commit run --all-files` | Run pre-commit hooks             | stdout           | Use after updating tooling or configs. |
| RUN-97 | `hatch build`                          | Build a package artifact         | `dist/`          | Run inside a package directory.        |
| RUN-98 | `tox`                                  | Run tox matrix and quality gates | `var/cache/tox/` | Uses `tox.ini`; can be slow.           |

---

## GitLab CI Branch Sync

- Pipeline file: `.gitlab-ci.yml`.
- Runs on pushes to `dev`.
- Gates: quality trends (lint/doc/layout), compliance report, fast tests.
- Sync job uses `python -m scripts.git.fast_forward_master` to fast-forward `master` from `dev`.
- Push auth requires `CI_REPOSITORY_URL` or `CI_PUSH_TOKEN` (preferred) or `CI_JOB_TOKEN` with write
  access.
- If `master` diverges, sync fails and requires manual resolution.

---

## Merge Request Hygiene

- If a dev -> master MR remains open after sync, close it as merged to avoid stale status.
- Use fast-forward only; avoid merge commits for `dev -> master` alignment.

---

## CI Local Equivalents

GitLab CI runs validation gates on branch and merge request pipelines; use these local commands to
reproduce the gates.

| CI Job | Local Command | Notes |
| --- | --- | --- |
| Quality trends    | `python -m scripts.maintenance.record_quality_trends` | RUN-99                                             |
| Compliance report | `python -m scripts.run.run_compliance_report`         | RUN-01                                             |
| Tests (fast)      | `python -m scripts.run.run_tests --fast`              | RUN-10                                             |
| Policy gates      | `python -m scripts.run.run_policy`                    | RUN-01                                             |
| Docs checks       | `python -m scripts.run.run_doc_checks`                | RUN-16                                             |
| Lint + format     | `make lint`                                           | RUN-76                                             |
| Commit messages   | `python -m scripts.checks.check_commit_messages`      | RUN-01 (local: `@{upstream}..HEAD`, use `--range`) |
| Pre-commit all    | `python -m pre_commit run --all-files`                | RUN-96                                             |
