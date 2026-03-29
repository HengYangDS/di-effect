---
id: CHG-20260305-refactor-opportunity-ssot-noshim-intelligence
status: accepted
owner: unassigned
date: 2026-03-05
summary: Upgraded SSOT shadow discovery from filename-only overlap to semantic title overlap.
links:
  spec:
  decision:
ssot_refs: []
---

# Refactor Opportunity SSOT and No-Shim Intelligence

---

## Summary

- Upgraded SSOT shadow discovery from filename-only overlap to semantic title overlap.
- Added markdown heading fingerprinting so SSOT shadow detection can surface duplicate
  authority even when files have different names.

- Upgraded No-Shim discovery with thin-export-surface detection for modules that mainly
  re-export symbols through `__all__`, even when they are not strictly `import_only`.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [tests/unit/scripts/test_discover_refactor_opportunities.py](../../../../tests/unit/scripts/test_discover_refactor_opportunities.py)

---

## Spec Delta

- Opportunity discovery coverage now explicitly includes:

  - SSOT semantic overlap by normalized H1 heading.
  - Thin export re-export surfaces as No-Shim candidates.

- Report metrics now better represent first-principles governance intent by making `SSOT`
  and `No-Shim` signals discoverable in real repositories.

---

## Risks

- Moderate false-positive risk for heading overlap if two unrelated docs intentionally
  share the same top-level title.

- Moderate false-positive risk for thin export surfaces in intentionally curated
  aggregation modules.

---

## Validation

- `python -m pytest -o addopts= -p no:cov`
  `tests/unit/scripts/test_discover_refactor_opportunities.py -q`

- `python -m scripts.maintenance.discover_refactor_opportunities`
- Verified metrics now include non-zero `ssot_shadow_surface` and `reexport_shim_surface`
  counts in generated report.

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
