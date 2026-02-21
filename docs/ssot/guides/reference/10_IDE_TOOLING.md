# IDE Tooling Alignment (PyCharm + Ruff + Mypy)

- **Status**: Active

- **Last Updated**: 2026-02-16

- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

- **Back**: [README.md](README.md)

## Goals

- Ensure IDE reformat output matches CLI (`ruff format`).
- Ensure IDE lint/type warnings match CLI gates (Ruff + Mypy).
- Keep Python 3.6+ compatibility while defaulting dev to Python 3.12.

______________________________________________________________________

## SSOT Sources

- `pyproject.toml` is the single source of truth for lint/format/type config.
- `.editorconfig` is the source of truth for indentation and line endings.
- `.config/ide/pycharm` stores the tracked PyCharm template (generated from SSOT).
- Runbooks: `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md` (RUN-90..92).

______________________________________________________________________

## PyCharm Baseline (Project Level)

- Set the project interpreter to Python 3.12 (default dev version).
- Set Python language level to 3.6 to catch incompatible syntax.
- Enable EditorConfig support so `.editorconfig` is enforced.
- Enable per-project code style and select the Project scheme for Python.
- Keep file encoding as UTF-8 and line separators as LF (EditorConfig will enforce).

______________________________________________________________________

## Ruff Integration (Reformat + Lint)

Use Ruff as the only formatter to guarantee CLI parity.

- Install/enable the JetBrains Ruff plugin (or use built-in Ruff support in newer IDEs).
- Enable Ruff integration in PyCharm settings.
- Enable **Use Ruff Format** (or equivalent) so Reformat uses Ruff.
- Enable **Run Ruff on Reformat Code**; optional: Run Ruff on Save.
- Enable Ruff import optimization; disable PyCharm "Optimize imports" to avoid drift.
- Ensure Ruff uses project configuration (`pyproject.toml`).
- Prefer a single global Ruff executable pinned to the repo version for cross-project consistency.
- If using a project environment, keep the Ruff version aligned to SSOT.

This guarantees IDE Reformat == `python -m ruff format`.

Note: Ruff only supports Python 3.7+ syntax; runtime compatibility remains 3.6.
Use the Python 3.6 syntax gate (RUN-06) for enforcement.

______________________________________________________________________

## Mypy Integration (Type Check)

- Use `pyproject.toml` for MyPy settings.
- Use the project interpreter, or set `DI_EFFECT_MYPY_PYTHON` to a Python with mypy installed.
- Run type checks from the IDE using the same interpreter as the CLI.
- CLI equivalent: `python -m scripts.run.run_mypy` (RUN-90).

______________________________________________________________________

## Inspection Parity Profiles

PyCharm has many inspections that can add extra warnings beyond Ruff/Mypy.
To avoid mismatches, create a dedicated inspection profile:

**Repo standard (strict parity required)**

- Disable all inspections except Ruff and Mypy.
- This removes IDE-only warnings so the IDE matches CLI gates exactly.
- `sync_ide_settings.py` enforces this for the Project Default profile.

______________________________________________________________________

## Automation (Recommended)

Run the sync script to keep the tracked template aligned with SSOT:

- `python -m scripts.sync.sync_ide_settings --ide-dir .config/ide/pycharm`
- `make ide-sync` (Makefile shortcut; syncs the template)
- `make ide-apply` (Makefile shortcut; applies the template to `.idea`)
- Preferred apply path (cross-platform): `python -m scripts.run.run_ide_apply`
- `python -m scripts.run.run_ide_apply` passes through `--ruff-mode`, `--ruff-path`, `--mypy-path`, `--run-on-save`, and `--no-run-on-save`.

Optional overrides (env or flags):

- `DI_EFFECT_IDE_SDK_NAME` / `--sdk-name`: set the PyCharm SDK name (default: `Python {tool.di_effect.python.default} (di-effect)`).
- `DI_EFFECT_IDE_RUFF_PATH` / `--ruff-path`: set the global Ruff executable path.
- `DI_EFFECT_IDE_MYPY_PATH` / `--mypy-path`: set the Mypy executable path.
- `--ruff-mode project`: bind Ruff to the project SDK instead of global.
- `--run-on-save` / `--no-run-on-save`: toggle Ruff run on save.
- Policy gate: `python -m scripts.run.run_policy` runs the IDE sync check against `.config/ide/pycharm`.
- Pre-commit: hook id `ide-settings-check` runs `sync_ide_settings.py --check --ide-dir .config/ide/pycharm`.
- Makefile check: `make ide-check` (equivalent to SSOT-29; checks the template).

To apply the template locally after opening the project in PyCharm:

- `make ide-apply`
- `python -m scripts.sync.sync_ide_settings --ide-dir .idea`
- `python -m scripts.run.run_ide_apply`

______________________________________________________________________

## Quick Checklist

- Ruff Format enabled for Reformat.
- Ruff import optimization enabled; PyCharm import optimizer disabled.
- MyPy uses `pyproject.toml` and the same interpreter as CLI.
- Python language level set to 3.6 for compatibility.
