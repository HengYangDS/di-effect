# Runbook: justfile + CI

- **Status**: Active
- **Last Updated**: 2026-03-06
- **Reference map**: [Runbooks Index](../README.md)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## justfile Shortcuts

`just` targets are convenience aliases. For gate/test/CI commands, Docker gate execution is the
default policy (`gate-dev` baseline, with lane-specific routing to `gate-ci`, `gate-docs`, and
`gate-security`).
`justfile` is the preferred task-runner surface.

| ID      | Command                            | Purpose                                | Outputs                                                                                                                                                                                                                                                                                                                                                                                                                                                        | Notes                                                                                                                                                                                      |
| ------- | ---------------------------------- | -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RUN-70  | `just policy`                      | justfile policy gate                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01.                                                                                                                                                                              |
| RUN-71  | `just test`                        | justfile test suite                    | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-10.                                                                                                                                                                              |
| RUN-71A | `just test-changed`                | Diff-based test selection              | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 (changed tests).                                                                                                                                                              |
| RUN-71B | `just test-changed-fast`           | Diff-based test selection (fast)       | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 with `--fast`.                                                                                                                                                                |
| RUN-72  | `just lock`                        | Regenerate all lockfiles               | `.config/requirements/requirements-dev.lock`, `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock` | Uses uv with a pinned Python version; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                                   |
| RUN-73  | `just lock-optional`               | Generate optional lockfiles            | `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock`                                               | Runs pydantic splits + pydantic2 profiles; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                              |
| RUN-74  | `just docs`                        | Build docs site                        | `var/artifacts/docs/html/`                                                                                                                                                                                                                                                                                                                                                                                                                                     | Wraps RUN-16 (Sphinx).                                                                                                                                                                     |
| RUN-74A | `just doc-checks-fast`             | Fast doc checks on changed Markdown    | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps `scripts.run.run_doc_checks_fast` with git diff defaults.                                                                                                                            |
| RUN-74B | `just precommit-fast`              | Pre-commit on staged files             | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs pre-commit without `--all-files` (use RUN-96 before release).                                                                                                                         |
| RUN-75  | `just check`                       | justfile policy + lint + tests         | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01 + RUN-90..92 + RUN-10.                                                                                                                                                        |
| RUN-75A | `just ci`                          | Docker full CI gate                    | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs `run_ci_pipeline --mode full` inside `gate-ci`.                                                                                                                                       |
| RUN-75B | `just ci-strict`                   | Docker strict CI gate                  | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs strict CI in `gate-ci` with hosted template presence/sync checks.                                                                                                                     |
| RUN-76  | `just lint`                        | justfile lint + format + type check    | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Ruff format/check + mypy + ty (RUN-90, RUN-90A, RUN-91, RUN-92).                                                                                                                           |
| RUN-77  | `just format`                      | Auto-format via Ruff                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Use before lint.                                                                                                                                                                           |
| RUN-78  | `just format-check`                | Ruff format check                      | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-92.                                                                                                                                                                      |
| RUN-79  | `just type-check`                  | Mypy + ty type check                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90 + RUN-90A.                                                                                                                                                            |
| RUN-79A | `just ty-check`                    | Ty-only supplemental type check        | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90A.                                                                                                                                                                     |
| RUN-79B | `just ty-baseline-refresh`         | Refresh tracked ty baseline            | `rules/lint/baselines/ty-baseline.json`                                                                                                                                                                                                                                                                                                                                                                                                                        | Use only after intentional debt re-baselining; pair with spec/change note.                                                                                                                 |
| RUN-79C | `just ty-baseline-check`           | Validate ty baseline governance        | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90B.                                                                                                                                                                     |
| RUN-79D | `just ty-baseline-report`          | Generate ty baseline analytics         | `var/reports/quality/ty-baseline-report.{json,md}`                                                                                                                                                                                                                                                                                                                                                                                                             | Generates fresh local planning report.                                                                                                                                                     |
| RUN-79E | `just ty-baseline-wave-plan`       | Generate ty debt wave plan             | `var/reports/quality/ty-baseline-wave-plan.{json,md}`                                                                                                                                                                                                                                                                                                                                                                                                          | Generates deterministic remediation waves from baseline diagnostics.                                                                                                                       |
| RUN-79F | `just ty-baseline-report-check`    | Verify ty baseline analytics freshness | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Check-only mode for existing report artifacts.                                                                                                                                             |
| RUN-79G | `just ty-baseline-wave-plan-check` | Verify ty debt wave-plan freshness     | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Check-only mode for existing wave-plan artifacts.                                                                                                                                          |
| RUN-81  | `just ide-check`                   | IDE settings sync check                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to SSOT-29.                                                                                                                                                                     |
| RUN-82  | `just ide-sync`                    | Sync IDE settings                      | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Updates the tracked template.                                                                                                                                                              |
| RUN-83  | `just ide-apply`                   | Apply IDE template locally             | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Preferred cross-platform: `python -m scripts.run.run_ide_apply` (wraps `sync_ide_settings.py`; supports `--ruff-mode`, `--ruff-path`, `--mypy-path`, `--run-on-save`, `--no-run-on-save`). |

---

## Packaging + CI

| ID      | Command                                                                            | Purpose                          | Outputs                 | Notes                                                                                                                                                                  |
| ------- | ---------------------------------------------------------------------------------- | -------------------------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-93  | `python -m pre_commit install`                                                     | Install pre-commit hooks         | `.git/hooks/`           | Requires ENV-19.                                                                                                                                                       |
| RUN-96  | `python -m pre_commit run --all-files`                                             | Run pre-commit hooks             | stdout                  | Matches CI pre-commit job (includes gitleaks, schema checks, nbstripout).                                                                                              |
| RUN-96A | `python -m pre_commit run gitleaks --all-files --hook-stage manual --color always` | Secrets scan                     | stdout                  | Mirrors CI `gitleaks` job (GitHub Actions + GitLab); CI uploads `var/reports/gitleaks/` (log + JSON).                                                                  |
| RUN-98  | `tox`                                                                              | Run tox matrix and quality gates | `var/cache/tox/`        | Uses `tox.ini`; in single-Python runtime `skip_missing_interpreters = true` can skip unavailable envs. Use local emulator matrix lanes for hard py36-py313 guarantees. |
| RUN-98A | `just gitleaks`                                                                    | Docker secrets scan              | `var/reports/gitleaks/` | Runs gitleaks lane in `gate-security`; if `.bin/gitleaks` exists, also writes JSON report.                                                                            |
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
- Keep Docker gate lanes as the baseline even when hosted CI is not enabled.
- Execution checklist: `docs/CI_EXECUTION_CHECKLIST.md`.

---

## CI Docker Equivalents

Hosted CI templates run validation gates in remote pipelines; use these Docker-gate commands to
reproduce the same baseline locally.

| CI Job                        | Docker-Gate Command                                                                                                                                                                                                                                | Notes                                                                                 |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Fast gate                     | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci python -m scripts.run.run_ci_pipeline --mode fast`                                                                                                                       | Equivalent to `just ci-fast`; uses policy local mode + changed-tests fast lane.       |
| Full gate                     | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci python -m scripts.run.run_ci_pipeline --mode full`                                                                                                                       | Equivalent to `just ci`.                                                              |
| Strict gate                   | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present`                                                           | Equivalent to `just ci-strict`.                                                       |
| Collaboration check           | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-dev python -m scripts.maintenance.harden_collaboration --refresh-cli-metadata --fail-on-open`                                                                               | Equivalent to `just collab-health`.                                                   |
| Collaboration fix             | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-dev python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata`                                                                                      | Equivalent to `just collab-autofix`.                                                  |
| Tests (fast)                  | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci python -m scripts.run.run_tests --fast`                                                                                                                                  | Equivalent to `just test-fast`.                                                       |
| Policy gates                  | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-dev python -m scripts.run.run_policy`                                                                                                                                       | Equivalent to `just policy`.                                                          |
| Lint + format + type checks   | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-dev just lint`                                                                                                                                                              | Preferred over ad-hoc host command chains.                                            |
| Pre-commit all                | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-dev python -m pre_commit run --all-files`                                                                                                                                   | Matches CI pre-commit semantics.                                                      |
| Secrets scan                  | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-security python -m scripts.run.run_gitleaks_local`                                                                                                                           | Equivalent to `just gitleaks`.                                                        |
| GitHub/GitLab local emulation | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci python -m scripts.run.run_ci_emulators --mode both`                                                                                                                      | Equivalent to `just ci-emulators`.                                                    |
| Tox matrix emulation          | `docker compose --project-name di-effect-autonomy -f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci python -m scripts.run.run_ci_emulators --mode both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml`          | Equivalent to `just ci-emulators-matrix`; recommended pre-release compatibility gate. |

Break-glass host execution (`DI_EFFECT_ALLOW_HOST_GATES=1`) is emergency-only and should be
temporary.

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
