---
id: CHG-20260308-discover-refactor-opportunities-profile-signals-extraction
status: accepted
owner: unassigned
date: 2026-03-08
summary: Split profile-analysis and structural-signal collection logic out of `scripts/maintenance/discover_refactor_opportunities.py` into:.
links:
  spec:
  decision:
ssot_refs: []
---

# Discover Refactor Opportunities Profile Signals Extraction

---

## Summary

- Split profile-analysis and structural-signal collection logic out of
  `scripts/maintenance/discover_refactor_opportunities.py` into:

  - [scripts/maintenance/refactor_profile_signals.py](../../../../scripts/maintenance/refactor_profile_signals.py)

- Kept compatibility by preserving prior private helper names in the main
  module as aliases/wrappers.

- Reduced `discover_refactor_opportunities.py` from 1820 lines to 1164 lines
  (below the script hard module-size threshold).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/refactor_profile_signals.py](../../../../scripts/maintenance/refactor_profile_signals.py)
- [tests/unit/scripts/test_discover_refactor_opportunities.py](../../../../tests/unit/scripts/test_discover_refactor_opportunities.py)
- [tests/unit/scripts/test_check_opportunity_discovery_scope.py](../../../../tests/unit/scripts/test_check_opportunity_discovery_scope.py)

---

## Spec Delta

- Opportunity discovery now composes a dedicated profile-signals kernel:

  - Python module AST profiling and complexity feature extraction.
  - DRY/MECE/SOLID-oriented structural signal derivation.
  - Layer-boundary and style-drift signal derivation.

- The composition root remains in `discover_refactor_opportunities.py` and
  retains CLI behavior plus private helper compatibility surface.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`

  - [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
  - [scripts/maintenance/refactor_profile_signals.py](../../../../scripts/maintenance/refactor_profile_signals.py)
  - [tests/unit/scripts/test_discover_refactor_opportunities.py](../../../../tests/unit/scripts/test_discover_refactor_opportunities.py)
  - [tests/unit/scripts/test_check_opportunity_discovery_scope.py](../../../../tests/unit/scripts/test_check_opportunity_discovery_scope.py)

- `pytest -q tests/unit/scripts/test_discover_refactor_opportunities.py --no-cov`
- `pytest -q tests/unit/scripts/test_check_opportunity_discovery_scope.py --no-cov`
- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
