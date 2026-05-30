# Design: Python 3.12 Native Root Surfaces

---

## Decision

Root-level active Python files are part of the governed Python source shape when the full policy
lane loads them during test or interpreter startup. The default modernization contract should
therefore cover these surfaces instead of limiting enforcement to packages, hooks, and tool modules.

This patch keeps the decision mechanical:

- `conftest.py` uses `Path | None` instead of `Optional[Path]`.
- `sitecustomize.py` imports `Callable` from `collections.abc`.

## Boundary

This change does not introduce new bootstrap behavior and does not widen startup responsibilities.
It only aligns root bootstrap syntax with the already active Python 3.12 quality contract.
