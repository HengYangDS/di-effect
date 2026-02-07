# Optional Tooling Configs

This directory holds optional developer tooling configs to keep the repo root
clean. These files are not required for normal development.

## pre-commit

Config: .config/.pre-commit-config.yaml

Install and run:
- Install: ENV-19.
- Install hooks: RUN-95.
- Run hooks: RUN-96.

## Notes

- Core settings live in pyproject.toml and scripts/ (see docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md).
- Keep root-required files in the repo root (.gitignore, tox.ini, etc).
