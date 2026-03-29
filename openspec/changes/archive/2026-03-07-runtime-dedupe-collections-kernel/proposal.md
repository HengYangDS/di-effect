---
id: CHG-20260307-runtime-dedupe-collections-kernel
status: accepted
owner: unassigned
date: 2026-03-07
summary: Added a shared workflow collections kernel for stable de-duplication and normalized string de-duplication.
links:
  spec:
  decision:
ssot_refs: []
---

# Runtime Dedupe Collections Kernel

---

## Summary

- Added a shared workflow collections kernel for stable de-duplication and normalized
  string de-duplication.

- Rewired autonomy/temporal maintenance scripts to delegate `_dedupe_items` logic to
  the shared kernel while keeping existing private helper entry points.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/workflow/collections.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/collections.py)
- [scripts/maintenance/generate_temporal_capacity_report.py](../../../../scripts/maintenance/generate_temporal_capacity_report.py)
- [scripts/maintenance/manage_autonomy_runtime.py](../../../../scripts/maintenance/manage_autonomy_runtime.py)
- [scripts/maintenance/manage_autonomy_service.py](../../../../scripts/maintenance/manage_autonomy_service.py)
- [scripts/maintenance/manage_temporal_runtime.py](../../../../scripts/maintenance/manage_temporal_runtime.py)
- [scripts/maintenance/manage_temporal_schedules.py](../../../../scripts/maintenance/manage_temporal_schedules.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
