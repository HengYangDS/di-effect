# Optional Tooling Configs

This directory holds optional developer tooling configs to keep the repo root
clean. These files are not required for normal development.

## pre-commit

Config: .config/.pre-commit-config.yaml

Install and run:
- Install: ENV-19.
- Install hooks: RUN-95.
- Run hooks: RUN-96.

Local hooks:
- ruff-check: lint (ruff check on changed files).
- ruff-format: format check (ruff format --check).
- mypy: type check (SSOT config from pyproject.toml).
- run-package-metadata-policy (RUN-65): keep package metadata extras tables synced.
- check-typevar-imports (SSOT-13): enforce canonical TypeVar imports in di-effect-core.

---

## Notes

- Core settings live in pyproject.toml and scripts/ (see docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md).
- Keep root-required files in the repo root (.gitignore, tox.ini, etc).
