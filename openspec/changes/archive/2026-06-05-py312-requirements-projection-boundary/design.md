# Design: py312-requirements-projection-boundary

---

## Boundary

This change clarifies existing projection boundaries. It does not move dependency authority out of
`pyproject.toml`, and it does not make generated requirements files editable source records.

Optional profile role metadata describes resolver lanes. A broad profile such as `dataeng` remains a
compatibility proof surface, not evidence that every framework in the profile is admitted into the
active architecture.

The MCP managed venv helper follows the same runtime floor as the repository. Explicit external
Python commands can still be selected by callers, but managed venv creation fails closed below
Python 3.12.

---

## Non-Goals

- Do not add optional dependency groups.
- Do not add compatibility shims for Python 3.10 or Python 3.11.
- Do not promote generated requirements projections into dependency authority.
