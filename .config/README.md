# Optional Tooling Configs

This directory holds optional developer tooling configs to keep the repo root
clean. These files are not required for normal development.

## pre-commit

Config: .config/.pre-commit-config.yaml

Install and run:

```bash
pip install pre-commit
pre-commit install --config .config/.pre-commit-config.yaml
pre-commit run --config .config/.pre-commit-config.yaml --all-files
```

## Notes

- Core settings live in pyproject.toml and scripts/ (see docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md).
- Keep root-required files in the repo root (.gitignore, tox.ini, etc).
