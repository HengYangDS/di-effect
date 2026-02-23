# Optional Tooling Configs

Non-runtime configs and templates live here to keep the repo root minimal. These files are required
by policy gates and CI templates but optional for day-to-day development.

## Directory Map

| Path                    | Purpose                                            | Source/Notes                                                   |
| ----------------------- | -------------------------------------------------- | -------------------------------------------------------------- |
| `.config/ci/`           | CI templates (GitHub, GitLab, Makefile, Renovate). | Copy into actual CI config; see `.config/ci/README.md`.        |
| `.config/env/`          | Runtime `.env` templates.                          | `.env` only; enforced by `scripts.checks.check_config_layout`. |
| `.config/ide/pycharm/`  | PyCharm template.                                  | Sync via `make ide-sync`, apply via `make ide-apply`.          |
| `.config/lint/`         | Lint/format configs.                               | Baselines and Vale styles live in `rules/lint/`.               |
| `.config/requirements/` | Generated requirement manifests.                   | RUN-61/RUN-63/RUN-72/RUN-73. Do not edit by hand.              |
| `.config/tooling/`      | Tooling env manifests (for example, Conda).        | See `.config/tooling/README.md`.                               |

---

## Rules

- Root-required configs stay in the repo root (`.pre-commit-config.yaml`, `pyproject.toml`,
  `tox.ini`).
- Runtime templates live only under `.config/env/`; tooling envs live under `.config/tooling/`.
- Lint baselines belong to `rules/lint/baselines/`, not `.config/lint/`.
- Requirements files are generated from `pyproject.toml`; regenerate instead of editing by hand.

---

## Workflows

### pre-commit

- Install: ENV-19. Hooks: RUN-93. Run all: RUN-96.
- Markdown checks run via `scripts.run.run_doc_checks_fast` (hook: `doc-checks-fast`).
- Doc metrics are a manual hook (`pre-commit run --all-files --hook-stage manual`).

### CI templates

- GitHub/GitLab templates live in `.config/ci/`.
- Python 3.12 jobs install from `.lock` files for faster, pinned resolution.
- Templates include optional pydantic1/2 test jobs to validate cross-version behavior.
- Pydantic2 profiles are separate jobs gated by `ENABLE_PYDANTIC2_PROFILES` in CI.

### Requirements

- Dev bundle: `requirements-dev.*` (RUN-61/RUN-72).
- Optional splits: `requirements-optional-pydantic*.txt` (RUN-63), locks via RUN-73.
- Pydantic2 profiles are `requirements-optional-pydantic2-*.txt`; use one per env.

---

## Notes

- Core settings live in `pyproject.toml` and `scripts/` (see the runbook registry).
