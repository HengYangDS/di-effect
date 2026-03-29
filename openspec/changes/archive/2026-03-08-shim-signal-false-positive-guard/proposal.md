---
id: CHG-20260308-shim-signal-false-positive-guard
status: accepted
owner: unassigned
date: 2026-03-08
summary: Hardened refactor-opportunity structural profiling to detect module-level defs nested under top-level control wrappers (`if/try/with/match`).
links:
  spec:
  decision:
ssot_refs: []
---

# Shim Signal False-Positive Guard

---

## Summary

- Hardened refactor-opportunity structural profiling to detect module-level
  defs nested under top-level control wrappers (`if/try/with/match`).

- Eliminated a `No-Shim` false-positive pattern where modules with real
  behavior were misclassified as thin re-export surfaces when defs were nested.

- Differentiated import-alias assignments from substantive value definitions,
  so `types/constants` style value surfaces are not treated as thin re-export layers.

- Added regression tests for two concrete patterns:

  - `TYPE_CHECKING` + runtime branch class definitions.
  - `try/except` fallback function definitions.
  - type/value surfaces that define canonical symbols via non-alias assignments.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/refactor_structural_signals.py](../../../../scripts/maintenance/refactor_structural_signals.py)
- [tests/unit/scripts/test_discover_refactor_opportunities.py](../../../../tests/unit/scripts/test_discover_refactor_opportunities.py)

---

## Spec Delta

- `reexport_shim_surface` classification now uses a more faithful AST profile:
  nested module-level defs count toward `functions/classes/public_defs`.

- `reexport_shim_surface` now also requires zero substantive value assignments
  (`assignments - alias_assignments == 0`) before classifying thin export surfaces.

- False positives are reduced for compat/runtime modules that intentionally
  declare symbols inside top-level control-flow wrappers.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`

  - [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
  - [scripts/maintenance/refactor_structural_signals.py](../../../../scripts/maintenance/refactor_structural_signals.py)
  - [tests/unit/scripts/test_discover_refactor_opportunities.py](../../../../tests/unit/scripts/test_discover_refactor_opportunities.py)

- `python -m pytest tests/unit/scripts/test_discover_refactor_opportunities.py -q --no-cov`
- `python -m scripts.maintenance.discover_refactor_opportunities`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
