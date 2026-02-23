# Add Python Architecture Checks

## Date

2026-02-23

---

## Summary

Add Import Linter contracts (compat/core isolation), Grimp JSON + Mermaid/GraphViz export, and
Pyreverse diagrams.

---

## Impacted Modules

- specs/
- decisions/
- changes/
- scripts/
- .config/
- pyproject.toml

---

## Spec Delta

- `specs/0004-architecture-checks-python.md`
- `decisions/0004-architecture-checks-python.md`

---

## Risks

- Import contracts may require iteration to avoid false positives.
- Grimp diagrams can grow large for broad package scopes.

---

## Validation

- `python -m scripts.run.run_import_linter`
- `python -m scripts.run.run_pyreverse -- di_effect_core`
- `python -m scripts.run.run_grimp -- di_effect_core`
- `python -m scripts.run.run_grimp -- di_effect_core --mermaid var/artifacts/diagrams/grimp/import-graph.mmd`
- `python -m scripts.run.run_grimp -- di_effect_core --graphviz var/artifacts/diagrams/grimp/import-graph.dot`

---

## Migration Notes

- Import Linter cache now defaults to `var/cache/import-linter` (root cache removed).
- Import Linter includes external packages to enable extension isolation checks.
