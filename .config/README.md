# Optional Tooling Configs

This directory keeps developer tooling configs out of the repo root. Files here are optional for
day-to-day work but required for policy gates and CI templates.

## Index

- Lint configs: `.config/lint/` (prose, Markdown; overview in `.config/lint/README.md`)
- Lint baselines + style rules: `rules/lint/`
- CI templates: `.config/ci/`
- Env templates: `.config/env/` (integration runtime; see `.config/env/README.md`)
- IDE template: `.config/ide/pycharm`
- Requirements manifests: `.config/requirements/` (see `.config/requirements/README.md`)
- Tooling envs: `.config/tooling/` (conda, others)

---

## Classification

- Templates: `.config/ci/`, `.config/ide/pycharm`, `.config/env/` (runtime `.env` examples only).
- Tooling configs: `.config/lint/`, `.config/tooling/` (developer tool definitions).
- Policy rules: `rules/lint/` (lint baselines + Vale styles).
- Generated manifests: `.config/requirements/` (regenerate via RUN-61/RUN-63/RUN-72/RUN-73).

---

## pre-commit

Install and run (config: `.pre-commit-config.yaml` at repo root). Pre-commit only auto-discovers its
config from the repo root, so keeping it there avoids `--config` flags everywhere:

- Install: ENV-19.
- Install hooks: RUN-93.
- Run hooks: RUN-96.

Local hooks:

- ruff-check: lint (ruff check on changed files).
- ruff-format: format check (ruff format --check).
- mypy: type check (SSOT via `python -m scripts.run.run_mypy`).
- check-module-layout (RUN-95): enforce module layout + section dividers.
- ide-settings-check: IDE settings sync check (SSOT parity, template under `.config/ide/pycharm`).
- run-package-metadata-policy (RUN-65): keep package metadata extras tables synced.
- check-typevar-imports (SSOT-13): enforce canonical TypeVar imports in di-effect-core.
- markdownlint: markdownlint-cli2 for non-SSOT Markdown.
- mermaid-render: render Mermaid blocks to validate syntax (honors `DI_EFFECT_MERMAID_JOBS`,
  `DI_EFFECT_MERMAID_JOBS_MIN`, `DI_EFFECT_MERMAID_JOBS_MAX`, and `DI_EFFECT_MERMAID_CACHE`; accepts
  `--mermaid-config`).

---

## Markdown lint configs

- `markdownlint-cli2`: `.config/lint/markdown/.markdownlint-cli2.yaml`
- `mermaid-cli`: `.config/lint/markdown/mermaid.json`
- `mdformat`: `.config/lint/markdown/.mdformat.toml` (config for scripts/run_markdown_format.py)

---

## CI templates

Tracked CI templates live under `.config/ci/` for reuse across platforms.

- GitHub Actions: `.config/ci/github-actions.yml.template`
- GitLab: `.config/ci/gitlab-ci.yml.template`
- Makefile CI: `.config/ci/makefile-ci.sh.template`
- Renovate: `.config/ci/renovate.json.template`

---

## Env templates

Runtime env templates live here (app/integration runtime). Tooling envs like Conda live under
`.config/tooling/`.

- Integration env template: `.config/env/integration/.env.integration.example` (copy to
  `.config/env/integration/.env.integration.local` for local overrides).

---

## Tooling envs

- Conda env file: `.config/tooling/conda/environment.yml` (see ENV-01 in the runbook).

---

## IDE template

Tracked PyCharm template lives at `.config/ide/pycharm`.

- Update template: `make ide-sync`
- Apply locally (after opening the project in PyCharm): `python -m scripts.run.run_ide_apply` (or
  `make ide-apply`, or `python -m scripts.sync.sync_ide_settings --ide-dir .idea`)

---

## Requirements manifests

- Dev requirements: `.config/requirements/requirements-dev.txt` (RUN-61).
- Optional splits: `.config/requirements/requirements-optional-pydantic1.txt`,
  `.config/requirements/requirements-optional-pydantic2.txt` (RUN-63).
- Lockfiles: `.config/requirements/*.lock` (RUN-72).

---

## Notes

- Core settings live in pyproject.toml and scripts/ (see
  docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md).
- Keep root-required files in the repo root (.gitignore, .gitattributes, pyproject.toml, tox.ini,
  etc).
