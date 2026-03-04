# Runbook: justfile + CI

- **Status**: Active
- **Last Updated**: 2026-03-04
- **Reference map**: [Runbooks Index](../README.md)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## justfile Shortcuts

`just` targets are convenience aliases. For strict cross-platform execution, use the Python command
listed in the corresponding RUN/SSOT entry. `justfile` is the preferred task-runner surface.

| ID      | Command                  | Purpose                             | Outputs                                                                                                                                                                                                                                                                                                                                                                                                                                                        | Notes                                                                                                                                                                                      |
| ------- | ------------------------ | ----------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RUN-70  | `just policy`            | justfile policy gate                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01.                                                                                                                                                                              |
| RUN-71  | `just test`              | justfile test suite                 | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-10.                                                                                                                                                                              |
| RUN-71A | `just test-changed`      | Diff-based test selection           | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 (changed tests).                                                                                                                                                              |
| RUN-71B | `just test-changed-fast` | Diff-based test selection (fast)    | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 with `--fast`.                                                                                                                                                                |
| RUN-72  | `just lock`              | Regenerate all lockfiles            | `.config/requirements/requirements-dev.lock`, `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock` | Uses uv with a pinned Python version; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                                   |
| RUN-73  | `just lock-optional`     | Generate optional lockfiles         | `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock`                                               | Runs pydantic splits + pydantic2 profiles; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                              |
| RUN-74  | `just docs`              | Build docs site                     | `var/artifacts/docs/html/`                                                                                                                                                                                                                                                                                                                                                                                                                                     | Wraps RUN-16 (Sphinx).                                                                                                                                                                     |
| RUN-74A | `just doc-checks-fast`   | Fast doc checks on changed Markdown | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps `scripts.run.run_doc_checks_fast` with git diff defaults.                                                                                                                            |
| RUN-74B | `just precommit-fast`    | Pre-commit on staged files          | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs pre-commit without `--all-files` (use RUN-96 before release).                                                                                                                         |
| RUN-75  | `just check`             | justfile policy + lint + tests      | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01 + RUN-90..92 + RUN-10.                                                                                                                                                        |
| RUN-75A | `just ci`                | Local full CI gate                  | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Cross-platform equivalent: `python -m scripts.run.run_ci_pipeline --mode full`.                                                                                                            |
| RUN-75B | `just ci-strict`         | Local strict CI gate                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs full gate + hosted template presence/sync checks.                                                                                                                                     |
| RUN-76  | `just lint`              | justfile lint + format + type check | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Ruff format/check + mypy + ty (RUN-90, RUN-90A, RUN-91, RUN-92).                                                                                                                           |
| RUN-77  | `just format`            | Auto-format via Ruff                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Use before lint.                                                                                                                                                                           |
| RUN-78  | `just format-check`      | Ruff format check                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-92.                                                                                                                                                                      |
| RUN-79  | `just type-check`        | Mypy + ty type check                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90 + RUN-90A.                                                                                                                                                            |
| RUN-79A | `just ty-check`          | Ty-only supplemental type check     | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90A.                                                                                                                                                                     |
| RUN-81  | `just ide-check`         | IDE settings sync check             | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to SSOT-29.                                                                                                                                                                     |
| RUN-82  | `just ide-sync`          | Sync IDE settings                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Updates the tracked template.                                                                                                                                                              |
| RUN-83  | `just ide-apply`         | Apply IDE template locally          | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Preferred cross-platform: `python -m scripts.run.run_ide_apply` (wraps `sync_ide_settings.py`; supports `--ruff-mode`, `--ruff-path`, `--mypy-path`, `--run-on-save`, `--no-run-on-save`). |

---

## Packaging + CI

| ID      | Command                                                                            | Purpose                          | Outputs                 | Notes                                                                                                                                                                  |
| ------- | ---------------------------------------------------------------------------------- | -------------------------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-93  | `python -m pre_commit install`                                                     | Install pre-commit hooks         | `.git/hooks/`           | Requires ENV-19.                                                                                                                                                       |
| RUN-96  | `python -m pre_commit run --all-files`                                             | Run pre-commit hooks             | stdout                  | Matches CI pre-commit job (includes gitleaks, schema checks, nbstripout).                                                                                              |
| RUN-96A | `python -m pre_commit run gitleaks --all-files --hook-stage manual --color always` | Secrets scan                     | stdout                  | Mirrors CI `gitleaks` job (GitHub Actions + GitLab); CI uploads `var/reports/gitleaks/` (log + JSON).                                                                  |
| RUN-98  | `tox`                                                                              | Run tox matrix and quality gates | `var/cache/tox/`        | Uses `tox.ini`; in single-Python runtime `skip_missing_interpreters = true` can skip unavailable envs. Use local emulator matrix lanes for hard py36-py313 guarantees. |
| RUN-98A | `just gitleaks`                                                                    | Local secrets scan               | `var/reports/gitleaks/` | Runs pre-commit gitleaks; if `.bin/gitleaks` exists, also writes JSON report.                                                                                          |
| RUN-98B | `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`          | Template drift check             | stdout                  | Add `--require-present` when hosted CI files are tracked/enforced.                                                                                                     |

---

## Hosted CI Templates (Optional)

- Source templates live under `.config/ci/`.
- Generate GitHub workflow:
  `python -m scripts.sync.sync_ci_templates --target github --force`.
- Generate GitLab pipeline:
  `python -m scripts.sync.sync_ci_templates --target gitlab --force`.
- Check generated hosted CI files against templates:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- Enforce generated hosted file presence while checking:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`.
- Keep local gates as the baseline even when hosted CI is not enabled.
- Execution checklist: `docs/CI_EXECUTION_CHECKLIST.md`.

---

## CI Local Equivalents

Hosted CI templates run validation gates in remote pipelines; use these local commands to reproduce
the same baseline when running repo-local only.

| CI Job                            | Local Command                                                                                                                                                                                                                                                             | Notes                                                                            |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Full local gate                   | `python -m scripts.run.run_ci_pipeline --mode full`                                                                                                                                                                                                                       | Pre-commit all-files + full policy + tests (`just ci` optional alias)            |
| Full gate + docs opportunity scan | `python -m scripts.run.run_ci_pipeline --mode full --auto-optimize-docs`                                                                                                                                                                                                  | Adds proactive docs/Mermaid opportunity detection before main CI stages.         |
| Strict local gate                 | `python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present`                                                                                                                                                           | Use when hosted CI files are enabled/tracked (`just ci-strict` optional alias)   |
| Collaboration check               | `python -m scripts.maintenance.harden_collaboration --refresh-cli-metadata --fail-on-open`                                                                                                                                                                                | Detects reproducibility drift and fails when open opportunities remain.          |
| Collaboration fix                 | `python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata`                                                                                                                                                                                       | Applies safe fixes and refreshes CLI inventory/completions.                      |
| Autonomous daily                  | `python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily`                                                                                                                                                                               | Unattended maintenance/sync cycle with evidence output.                          |
| Quality trends                    | `python -m scripts.maintenance.record_quality_trends`                                                                                                                                                                                                                     | RUN-99                                                                           |
| Compliance report                 | `python -m scripts.run.run_compliance_report`                                                                                                                                                                                                                             | RUN-01                                                                           |
| Tests (fast)                      | `python -m scripts.run.run_tests --fast`                                                                                                                                                                                                                                  | RUN-10                                                                           |
| Policy gates                      | `python -m scripts.run.run_policy`                                                                                                                                                                                                                                        | RUN-01                                                                           |
| Docs checks                       | `python -m scripts.run.run_doc_checks`                                                                                                                                                                                                                                    | RUN-16                                                                           |
| Lint + format                     | `python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py && python -m scripts.run.run_mypy && python -m scripts.run.run_ty && python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py` | RUN-76                                                                           |
| Commit messages                   | `python -m scripts.checks.check_commit_messages`                                                                                                                                                                                                                          | RUN-01 (local: `@{upstream}..HEAD`, use `--range`)                               |
| Pre-commit all                    | `python -m pre_commit run --all-files`                                                                                                                                                                                                                                    | RUN-96 (CI: pre-commit job installs node for Spectral)                           |
| Secrets scan                      | `python -m pre_commit run gitleaks --all-files --hook-stage manual --color always`                                                                                                                                                                                        | RUN-96A (CI: uploads `var/reports/gitleaks/`)                                    |
| Local secrets scan                | `python -m scripts.run.run_gitleaks_local`                                                                                                                                                                                                                                | RUN-98A (uses pre-commit + optional binary JSON; `just gitleaks` optional alias) |
| GitHub Actions local emulation    | `python -m scripts.run.run_act`                                                                                                                                                                                                                                           | Requires `act`; can be invoked via `just act`.                                   |
| GitLab CI local emulation         | `python -m scripts.run.run_gitlab_ci_local`                                                                                                                                                                                                                               | Requires `gitlab-ci-local` (or `npx` fallback); `just gitlab-ci-local`.          |
| GitHub local tox matrix           | `python -m scripts.run.run_ci_emulators --mode github --act-workflow .config/ci/act.local.matrix.yml`                                                                                                                                                                     | Uses Python matrix + `tox -e pyXY --skip-missing-interpreters false`.            |
| GitLab local tox matrix           | `python -m scripts.run.run_ci_emulators --mode gitlab --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml`                                                                                                                                                       | Uses container matrix + `tox -e pyXY --skip-missing-interpreters false`.         |
| Both local tox matrix lanes       | `python -m scripts.run.run_ci_emulators --mode both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml`                                                                                                          | Recommended Docker-first hard compatibility gate before release.                 |

---

## Mermaid Fast Gate (Agentic)

Fast gate command:

```bash
python -m scripts.run.run_agentic_mermaid_ci_gate \
  --run-workflow \
  --workflow-skip-likec4 \
  --compare-cache \
  --max-warnings 0
```

Full-scope periodic audit (scheduled/manual):

```bash
python -m scripts.run.run_agentic_mermaid_pipeline \
  --run-workflow \
  --workflow-skip-likec4 \
  --dry-run \
  --fail-on-pending \
  --max-warnings 0 \
  --compare-root . \
  --no-compare-cache docs examples README.md
```

- Fast gate scope defaults to changed markdown under `docs/`, `examples/`, and root `README.md`.

- Performance threshold resolution in CI + `--compare-cache` mode:
  `--max-workflow-seconds` CLI > `DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS` >
  adaptive history > default `6.0`.

- Workflow duration history file:
  `var/artifacts/docs/diagram-design/workflow_seconds_history.json`.

- Latest workflow duration sample source:
  `var/artifacts/docs/diagram-design/agentic_pipeline_report.json`.

- Adaptive threshold tuning knobs:

  - `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES` (default `5`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_WINDOW` (default `40`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO` (default `0.1`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS` (default `6.0`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS` (default `30.0`)
  - `DI_EFFECT_MERMAID_HISTORY_LIMIT` (default `60`)

- `check_mermaid_render --compare-cache` uses scope-aware artifact lifecycle:
  stale artifacts in current scope are pruned, other-scope cache entries are retained.

- Fully autonomous discovery + apply command (changed markdown scope by default):

  ```bash
  python -m scripts.maintenance.auto_optimize_docs \
    --apply --checks --workflow-skip-likec4 --compare-cache
  ```

  The command auto-detects Mermaid and Markdown opportunities, applies safe normalizations, runs the
  agentic Mermaid pipeline when Mermaid blocks exist, then executes post-checks and writes
  `var/artifacts/docs/auto-optimize/report.json`.
