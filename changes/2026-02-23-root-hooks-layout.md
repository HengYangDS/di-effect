# Clarify Repo Hook and Startup Layout

## Date

2026-02-23

---

## Summary

- Reorganized root-level hook and startup modules to follow the module layout schema and explicitly
  separate helpers, public hooks, and module state.
- Pre-commit hook now targets the root `.pre-commit-config.yaml`.

---

## Impacted Modules

- `.githooks/pre-commit`
- `conftest.py`
- `sitecustomize.py`

---

## Spec Delta

- None.

---

## Risks

- `sitecustomize` now surfaces non-`ImportError` failures when wiring `emit_line`.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Migration Notes

- None.
