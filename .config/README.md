# Optional Tooling Configs

Non-runtime configs and templates live here to keep the repo root minimal. These files are required
by policy gates and CI templates but optional for day-to-day development.

---

## Layer Model

- **Source**: Curated inputs (human-maintained templates and configs).
- **Generated**: Script outputs derived from SSOT (regenerate, do not edit by hand).
- **Consumers**: The scripts, hooks, or external systems that read the config.

---

## Directory Map

| Path                    | Role      | Source of Truth                                                     | Primary Consumers                           |
| ----------------------- | --------- | ------------------------------------------------------------------- | ------------------------------------------- |
| `.config/ci/`           | Source    | Curated CI templates                                                | External CI configs, policy/test pipelines  |
| `.config/env/`          | Source    | Runtime `.env` templates                                            | Integration stack + runtime tooling         |
| `.config/ide/pycharm/`  | Template  | SSOT + synced IDE defaults                                          | `scripts.run.run_ide_apply`, local `.idea/` |
| `.config/lint/`         | Source    | Lint/format configs                                                 | Pre-commit + `scripts.run.run_*` lint gates |
| `.config/requirements/` | Generated | [`pyproject.toml`](../pyproject.toml) + RUN-61/RUN-63/RUN-72/RUN-73 | ENV-02/03/04/17/18 + CI install steps       |
| `.config/tooling/`      | Source    | Tooling env manifests (conda/venv templates)                        | ENV-01 + local tooling bootstrap            |

---

## Rules

- Root-required configs stay in the repo root
  ([`.pre-commit-config.yaml`](../.pre-commit-config.yaml),
  [`pyproject.toml`](../pyproject.toml), [`tox.ini`](../tox.ini)).
- Runtime templates live only under `.config/env/`; tooling envs live under `.config/tooling/`.
- Lint baselines belong to `rules/lint/baselines/`, not `.config/lint/`.
- Requirements files are generated from [`pyproject.toml`](../pyproject.toml); regenerate instead of
  editing by hand.
- `.config/` is a curated config surface. Do not store runtime artifacts or outputs here.

---

## Workflows

### pre-commit

- Install: ENV-19. Hooks: RUN-93. Run all: RUN-96.
- Markdown checks run via `scripts.run.run_doc_checks_fast` (hook: `doc-checks-fast`).
- Doc metrics are a manual hook (`pre-commit run --all-files --hook-stage manual`).

### Root placement (why [`.pre-commit-config.yaml`](../.pre-commit-config.yaml) is here)

- pre-commit discovers configs by walking upward from the git root; keeping the file at the repo
  root avoids tool-specific flags and keeps hooks consistent across clones.

### CI templates

- GitHub/GitLab templates live in `.config/ci/`.
- Generate hosted files on demand with `python -m scripts.sync.sync_ci_templates`.
- Validate generated files against templates with
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- Enforce generated hosted file presence with
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`.
- Local platform-agnostic baseline gate: `python -m scripts.run.run_ci_pipeline --mode full`
  (optional alias: `just ci`).
- Local strict gate: `python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present`
  (optional alias: `just ci-strict`).
- Python 3.12 jobs install from `.lock` files for faster, pinned resolution.
- Templates include optional pydantic1/2 test jobs to validate cross-version behavior.
- Pydantic2 profiles are separate jobs gated by `ENABLE_PYDANTIC2_PROFILES` in CI.

### Requirements

- Dev bundle: `requirements-dev.*` (RUN-61/RUN-72).
- Optional splits: `requirements-optional-pydantic*.txt` (RUN-63), locks via RUN-73.
- Pydantic2 profiles are `requirements-optional-pydantic2-*.txt`; use one per env.

---

## Notes

- Core settings live in [`pyproject.toml`](../pyproject.toml) and `scripts/` (see the runbook
  registry).
