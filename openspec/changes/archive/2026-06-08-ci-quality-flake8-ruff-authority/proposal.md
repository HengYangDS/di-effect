# Proposal: ci-quality-flake8-ruff-authority-20260608

## Summary

Make Ruff the explicit Python style-lint authority and prevent retired flake8 configuration surfaces
from returning as parallel CI inputs.

---

## Why

The repository already runs Ruff for Python linting, formatting checks, docstring style, and
flake8-family rule compatibility such as `flake8-quotes`. A standalone flake8 runner is not present
in dependencies, CI, pre-commit, or policy gates. Leaving that authority implicit allows unreviewed
reintroduction of `.flake8`, `flake8.ini`, or `setup.cfg` config surfaces that split lint behavior
away from Ruff.

---

## What Changes

- Treat standalone flake8 configuration files as retired CI inputs.
- Keep Ruff `flake8-*` compatibility rule names valid as Ruff selector/config namespaces.
- Expand config-layout tests so `.config/lint/python` rejects common flake8 config filenames.
- Expand root-layout tests so root `.flake8` and `setup.cfg` remain non-entrypoints.
- Document that flake8 has no unique active role in this repository beyond Ruff's compatibility rule
  families.
- Normalize a rebased OpenSpec archive bucket whose repeated date suffix blocks the archive-layout
  closeout gate.
- Format rebased OpenSpec archive follow-up and residual prose exposed by the full mdformat closeout
  gate.
- Align and format the rebased task-branch module dependency contract with its OpenSpec archive
  identity dependency.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=python-lint-authority-flake8-ruff; reuse=extend; change=Python lint
  proof treats Ruff as the only active Python style-lint runner while preserving Ruff flake8-family
  selectors as Ruff-owned compatibility rules; facet:lifecycle=implementation,validation;
  facet:surface=cli,docs; facet:authority=repo-local

---

## Non-Goals

- Removing Ruff `flake8-*` rule-family configuration such as `tool.ruff.lint.flake8-quotes`.
- Removing tox as a root tool entrypoint.
- Adding a standalone flake8 runner, dependency, or baseline.
