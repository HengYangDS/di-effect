# Runtime Dedupe Collections Kernel

## Date

2026-03-07

---

## Summary

- Added a shared workflow collections kernel for stable de-duplication and normalized
  string de-duplication.
- Rewired autonomy/temporal maintenance scripts to delegate `_dedupe_items` logic to
  the shared kernel while keeping existing private helper entry points.

---

## Impacted Modules

- `packages/di-effect-tooling/src/di_effect_tooling/workflow/collections.py`
- `scripts/maintenance/generate_temporal_capacity_report.py`
- `scripts/maintenance/manage_autonomy_runtime.py`
- `scripts/maintenance/manage_autonomy_service.py`
- `scripts/maintenance/manage_temporal_runtime.py`
- `scripts/maintenance/manage_temporal_schedules.py`

---

## Spec Delta

- Introduced shared public helpers:
  - `dedupe_preserve_order`
  - `normalize_and_dedupe_strings`
- Runtime scripts now consume shared dedupe primitives instead of local ad-hoc loops.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/collections.py`
  `scripts/maintenance/generate_temporal_capacity_report.py`
  `scripts/maintenance/manage_autonomy_runtime.py`
  `scripts/maintenance/manage_autonomy_service.py`
  `scripts/maintenance/manage_temporal_runtime.py`
  `scripts/maintenance/manage_temporal_schedules.py`

---

## Migration Notes

- None.
