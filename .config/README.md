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

| Path                                              | Role      | Source of Truth                                                                                                                                                                                                                                                                                                                                                                             | Primary Consumers                                                                                                                                                             |
| ------------------------------------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`.config/ci/`](ci/README.md)                     | Source    | Curated CI templates                                                                                                                                                                                                                                                                                                                                                                        | External CI configs, policy/test pipelines                                                                                                                                    |
| [`.config/env/`](env/README.md)                   | Source    | Runtime `.env` templates                                                                                                                                                                                                                                                                                                                                                                    | Integration stack + runtime tooling                                                                                                                                           |
| [`.config/ide/pycharm/`](ide/pycharm/)            | Template  | SSOT + synced IDE defaults                                                                                                                                                                                                                                                                                                                                                                  | `scripts.run.run_ide_apply`, local `.idea/`                                                                                                                                   |
| [`.config/lint/`](lint/README.md)                 | Source    | Lint/format configs                                                                                                                                                                                                                                                                                                                                                                         | Pre-commit + `scripts.run.run_*` lint gates                                                                                                                                   |
| [`.config/requirements/`](requirements/README.md) | Generated | [`pyproject.toml`](../pyproject.toml) + [RUN-61](../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)/[RUN-63](../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)/[RUN-72](../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts)/[RUN-73](../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts) | [Environment Setup](../docs/guides/reference/runbook-registry.md#environment-setup) (ENV-03/04/17/18) + CI install steps                                                      |
| [`.config/tooling/`](tooling/README.md)           | Source    | Tooling env manifests + tracked host env contract                                                                                                                                                                                                                                                                                                                                           | [ENV-00](../docs/guides/reference/runbook-registry.md#environment-setup) / [ENV-01](../docs/guides/reference/runbook-registry.md#environment-setup) + local tooling bootstrap |

---

## Rules

- Root-required configs stay in the repo root
  ([`.pre-commit-config.yaml`](../.pre-commit-config.yaml),
  [`pyproject.toml`](../pyproject.toml), [`tox.ini`](../tox.ini)).
- Runtime templates live only under [`.config/env/`](env/README.md); tooling envs live under
  [`.config/tooling/`](tooling/README.md).
- Lint baselines belong to [`rules/lint/baselines/`](../rules/lint/baselines/), not
  [`.config/lint/`](lint/README.md).
- Requirements files are generated from [`pyproject.toml`](../pyproject.toml); regenerate instead of
  editing by hand.
- [`.config/`](./) is a curated config surface. Do not store runtime artifacts or outputs here.

---

## Workflows

### pre-commit

- Validate or repair toolchain: [ENV-19](../docs/guides/reference/runbook-registry.md#environment-setup).
  Hooks: [RUN-93](../docs/guides/reference/runbook-registry-justfile-and-ci.md#packaging--ci).
  Run all: [RUN-96](../docs/guides/reference/runbook-registry-justfile-and-ci.md#packaging--ci).
- Markdown checks run via `scripts.run.run_doc_checks_fast`
  ([`run_doc_checks_fast.py`](../scripts/run/run_doc_checks_fast.py); hook:
  `doc-checks-fast`).
- Doc metrics are a manual hook (`pre-commit run --all-files --hook-stage manual`).

### Root placement (why [`.pre-commit-config.yaml`](../.pre-commit-config.yaml) is here)

- pre-commit discovers configs by walking upward from the git root; keeping the file at the repo
  root avoids tool-specific flags and keeps hooks consistent across clones.

### CI templates

- GitHub/GitLab templates live in [`.config/ci/`](ci/README.md).
- Generate hosted files on demand with `python -m scripts.sync.sync_ci_templates`
  ([`sync_ci_templates.py`](../scripts/sync/sync_ci_templates.py)).
- Validate generated files against templates with
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- Enforce generated hosted file presence with
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`.
- Local platform-agnostic baseline gate:
  `python -m scripts.run.run_ci_pipeline --mode full`
  ([`run_ci_pipeline.py`](../scripts/run/run_ci_pipeline.py); optional alias: `just ci`).
- Local strict gate:
  `python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present`
  (same command source; optional alias: `just ci-strict`).
- Python 3.12 jobs install from `.lock` files for faster, pinned resolution.
- Templates include optional pydantic1/2 test jobs to validate cross-version behavior.
- Pydantic2 profiles are separate jobs gated by `ENABLE_PYDANTIC2_PROFILES` in CI.

### Requirements

- Dev bundle: see [`.config/requirements/`](requirements/README.md) for
  [`requirements-dev.txt`](requirements/requirements-dev.txt) and
  [`requirements-dev.lock`](requirements/requirements-dev.lock)
  ([RUN-61](../docs/guides/reference/runbook-registry.md#dependency--tooling-sync),
  [RUN-72](../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- Optional splits: see [`.config/requirements/`](requirements/README.md) for
  `requirements-optional-pydantic*.txt` and matching `.lock` files
  ([RUN-63](../docs/guides/reference/runbook-registry.md#dependency--tooling-sync),
  [RUN-73](../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- Pydantic2 profiles are `requirements-optional-pydantic2-*.txt`; use one per env.

---

## Notes

- Core settings live in [`pyproject.toml`](../pyproject.toml) and [`scripts/`](../scripts/) (see the
  [runbook registry](../docs/guides/reference/runbook-registry.md)).
