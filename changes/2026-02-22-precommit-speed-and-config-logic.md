# Pre-commit Speedups + Config Organization

## Date

2026-02-23

---

## Summary

- Add `make precommit-fast`, `make test-changed`, and `make test-changed-fast` for faster loops.
- Increase parallelism for SSOT doc format/size checks in pre-commit.
- Move lint baselines and Vale style rules into `rules/lint` to keep `.config` config-only.
- Rename the PyCharm module template to `project.iml` and update sync paths.
- Expand `.config` documentation to clarify classification and env/tooling rules.

---

## Impacted Modules

- `.pre-commit-config.yaml`
- `Makefile`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `docs/ssot/guides/reference/06_REPO_LAYOUT.md`
- `.config/README.md`
- `.config/env/README.md`
- `.config/tooling/README.md`
- `.config/lint/README.md`
- `.config/lint/docstrings/README.md`
- `.config/lint/prose/README.md`
- `.config/lint/prose/vale/vale.ini`
- `.config/ide/README.md`
- `.config/ide/pycharm/project.iml`
- `pyproject.toml`
- `scripts/run/run_vale.py`
- `scripts/sync/sync_ide_settings.py`
- `rules/lint/README.md`
- `rules/lint/baselines/pydoclint-baseline.json`
- `rules/lint/baselines/vale-baseline.json`
- `rules/lint/vale/styles/project/Terms.yml`
- `rules/lint/vale/styles/project/Weasel.yml`

---

## Spec Delta

- Add RUN-71A/RUN-71B and RUN-74B to the runbook.

---

## Risks

- Low: config/layout refactor; verify lint baseline paths and IDE sync template name.

---

## Validation

- `python -m pre_commit run --all-files`

---

## Migration Notes

- Prefer `make precommit-fast` and `make test-changed*` during iteration, then run RUN-96 before
  release.
- Vale + pydoclint baselines now live under `rules/lint/baselines/`.
- PyCharm template module file is now `project.iml` under `.config/ide/pycharm/`.
