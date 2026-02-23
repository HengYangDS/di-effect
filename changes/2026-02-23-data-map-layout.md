# Fix Data Map Script Divider Spacing

## Date

2026-02-23

---

## Summary

- Added the required blank line after the Local Imports divider in the data map snapshot script to
  satisfy the module layout linter.

---

## Impacted Modules

- `tools/data_map/scripts/generate_snapshot.py`

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m scripts.checks.check_module_layout` (set `DI_EFFECT_MODULE_LAYOUT_FULL=1` for full
  scan)

---

## Migration Notes

- None.
