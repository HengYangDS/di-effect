---
id: CHG-20260305-refactor-opportunity-engine-structural-modularization
status: accepted
owner: unassigned
date: 2026-03-05
summary: Split structural and SSOT shadow signal logic out of the monolithic refactor opportunity script.
links:
  spec:
  decision:
ssot_refs: []
---

# Refactor Opportunity Engine Structural Modularization

---

## Summary

- Split structural and SSOT shadow signal logic out of the monolithic refactor opportunity script.
- Introduced internal helper modules for signal collection while preserving public behavior in
  `scripts/maintenance/discover_refactor_opportunities.py` through private wrapper functions.

- Kept action semantics and scoring unchanged to avoid behavioral drift during decomposition.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/\_refactor_structural_signals.py](../../../../scripts/maintenance/_refactor_structural_signals.py)
- [scripts/maintenance/\_refactor_ssot_signals.py](../../../../scripts/maintenance/_refactor_ssot_signals.py)

---

## Spec Delta

- Refactor opportunity discovery now has a modular internal architecture:

  - Structural signals (`DRY`, semantic clone, `SOLID`, shim/deprecated surfaces)
    are isolated in `_refactor_structural_signals.py`.

  - SSOT shadow document overlap detection is isolated in `_refactor_ssot_signals.py`.

- The primary entry script remains the SSOT execution surface, but implementation detail is
  decomposed for safer iterative evolution and future extractor-level testing.

---

## Risks

- Low behavioral risk from wrapper indirection and module boundary changes.
- Medium maintainability risk if helper modules diverge from core script conventions; mitigated
  by module layout/policy checks.

---

## Validation

- `python -m ruff check scripts/maintenance/discover_refactor_opportunities.py`
- `python -m ruff check scripts/maintenance/_refactor_structural_signals.py`
- `python -m ruff check scripts/maintenance/_refactor_ssot_signals.py`
- `python -m pytest tests/unit/scripts/test_discover_refactor_opportunities.py -q --no-cov`
- `python -m scripts.maintenance.discover_refactor_opportunities`
- `python -m scripts.run.run_policy`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
