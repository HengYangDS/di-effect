# Optional Tooling Configs

This directory holds developer tooling configs and manifests to keep the repo
root clean. These files are not required for normal development.

## pre-commit

Config: .config/.pre-commit-config.yaml

Install and run:

- Install: ENV-19.
- Install hooks: RUN-93.
- Run hooks: RUN-96.

Local hooks:

- ruff-check: lint (ruff check on changed files).
- ruff-format: format check (ruff format --check).
- mypy: type check (SSOT via scripts/run/run_mypy.py).
- ide-settings-check: IDE settings sync check (SSOT parity, template under `.config/ide/pycharm`).
- run-package-metadata-policy (RUN-65): keep package metadata extras tables synced.
- check-typevar-imports (SSOT-13): enforce canonical TypeVar imports in di-effect-core.

______________________________________________________________________

## CI templates

Tracked CI templates live under `.config/ci/` for reuse across platforms.

- GitHub Actions: `.config/ci/github-actions.yml.template`
- GitLab: `.config/ci/gitlab-ci.yml.template`

______________________________________________________________________

## Env templates

- Conda env file: `.config/env/environment.yml` (see ENV-01 in the runbook).
- Integration env template: `.config/env/.env.integration.example`
  (copy to `.config/env/.env.integration.local` for local overrides).

______________________________________________________________________

## IDE template

Tracked PyCharm template lives at `.config/ide/pycharm`.

- Update template: `make ide-sync`
- Apply locally (after opening the project in PyCharm): `python -m scripts.run.run_ide_apply`
  (or `make ide-apply`, or `python -m scripts.sync.sync_ide_settings --ide-dir .idea`)

______________________________________________________________________

## Requirements manifests

- Dev requirements: `.config/requirements/requirements-dev.txt` (RUN-61).
- Optional splits: `.config/requirements/requirements-optional-pydantic1.txt`,
  `.config/requirements/requirements-optional-pydantic2.txt` (RUN-63).
- Lockfiles: `.config/requirements/*.lock` (RUN-72).

______________________________________________________________________

## Notes

- Core settings live in pyproject.toml and scripts/ (see docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md).
- Keep root-required files in the repo root (.gitignore, .gitattributes, pyproject.toml, tox.ini, etc).
