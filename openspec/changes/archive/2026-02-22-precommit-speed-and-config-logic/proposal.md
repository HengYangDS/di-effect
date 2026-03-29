---
id: CHG-20260222-precommit-speed-and-config-logic
status: accepted
owner: unassigned
date: 2026-02-22
summary: Add task-runner commands `precommit-fast`, `test-changed`, and `test-changed-fast` for faster loops.
links:
  spec:
  decision:
ssot_refs: []
---

# Pre-commit Speedups + Config Organization

---

## Summary

- Add task-runner commands `precommit-fast`, `test-changed`, and `test-changed-fast` for faster loops.
- Increase parallelism for SSOT doc format/size checks in pre-commit.
- Move lint baselines and Vale style rules into `rules/lint` to keep `.config` config-only.
- Group lint configs under `.config/lint/{python,markdown,prose}/` with tool-specific filenames
  (Bandit, Import Linter, docstrings, markdownlint, mdformat, codespell, vale).

- Make the domain subdirectory layout the canonical lint config policy.
- Use `PYTHON_DATAENG_LOCK` to pin the dataeng optional lockfile (override default Python when
  needed).

- Rename the PyCharm module template to `project.iml` and update sync paths.
- Expand `.config` documentation to clarify classification and env/tooling rules.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [justfile](../../../../justfile)
- `docs/ssot/guides/reference/runbook-registry.md`
- `docs/ssot/guides/reference/repo-layout.md`
- [.config/README.md](../../../../.config/README.md)
- [.config/env/README.md](../../../../.config/env/README.md)
- [.config/tooling/README.md](../../../../.config/tooling/README.md)
- [.config/requirements/README.md](../../../../.config/requirements/README.md)
- [.config/lint/README.md](../../../../.config/lint/README.md)
- [.config/lint/python/README.md](../../../../.config/lint/python/README.md)
- [.config/lint/python/bandit.toml](../../../../.config/lint/python/bandit.toml)
- [.config/lint/python/import-linter.ini](../../../../.config/lint/python/import-linter.ini)
- [.config/lint/python/docstr-coverage.yaml](../../../../.config/lint/python/docstr-coverage.yaml)
- [.config/lint/prose/README.md](../../../../.config/lint/prose/README.md)
- [.config/lint/prose/vale.ini](../../../../.config/lint/prose/vale.ini)
- [.config/ide/README.md](../../../../.config/ide/README.md)
- [.config/ide/pycharm/project.iml](../../../../.config/ide/pycharm/project.iml)
- [pyproject.toml](../../../../pyproject.toml)
- [scripts/run/run_vale.py](../../../../scripts/run/run_vale.py)
- [scripts/sync/sync_ide_settings.py](../../../../scripts/sync/sync_ide_settings.py)
- [rules/lint/README.md](../../../../rules/lint/README.md)
- `rules/lint/baselines/pydoclint-baseline.json`
- `rules/lint/baselines/vale-baseline.json`
- [rules/lint/vale/styles/project/Terms.yml](../../../../rules/lint/vale/styles/project/Terms.yml)
- [rules/lint/vale/styles/project/Weasel.yml](../../../../rules/lint/vale/styles/project/Weasel.yml)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Prefer `just precommit-fast` and `just test-changed*` during iteration, then run RUN-96 before
  release.

- Vale + pydoclint baselines now live under `rules/lint/baselines/`.
- PyCharm template module file is now `project.iml` under `.config/ide/pycharm/`.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
