---
id: CHG-20260223-root-hooks-layout
status: accepted
owner: unassigned
date: 2026-02-23
summary: Reorganized root-level hook and startup modules to follow the module layout schema and explicitly separate helpers, public hooks, and module state.
links:
  spec:
  decision:
ssot_refs: []
---

# Clarify Repo Hook and Startup Layout

---

## Summary

- Reorganized root-level hook and startup modules to follow the module layout schema and explicitly
  separate helpers, public hooks, and module state.

- Pre-commit hook now targets the root `.pre-commit-config.yaml`.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.githooks/pre-commit](../../../../.githooks/pre-commit)
- [conftest.py](../../../../conftest.py)
- [sitecustomize.py](../../../../sitecustomize.py)

---

## Spec Delta

- None.

---

## Risks

- `sitecustomize` now surfaces non-`ImportError` failures when wiring `emit_line`.

---

## Validation

- Not run (not requested).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
