# Autonomous Evolve Causality Runtime Extraction

## Date

2026-03-08

---

## Summary

- Split `scripts/maintenance/autonomous_evolve.py` into cohesive submodules:
  - `scripts/maintenance/autonomous_evolve_causality.py`
  - `scripts/maintenance/autonomous_evolve_runtime.py`
- Kept backward-compatible private symbol access in
  `scripts/maintenance/autonomous_evolve.py` via explicit alias exports.
- Reduced monolith size of `autonomous_evolve.py` from 1716 lines to 1194 lines
  (below the script hard module-size threshold).

---

## Impacted Modules

- `scripts/maintenance/autonomous_evolve.py`
- `scripts/maintenance/autonomous_evolve_causality.py`
- `scripts/maintenance/autonomous_evolve_runtime.py`
- `tests/unit/scripts/test_autonomous_evolve.py`

---

## Spec Delta

- `autonomous_evolve` now uses explicit capability seams:
  - Causality analysis and report persistence are owned by
    `autonomous_evolve_causality`.
  - Basic runtime command/id helpers are owned by
    `autonomous_evolve_runtime`.
- The composition root (`autonomous_evolve.py`) retains CLI semantics and
  existing test entrypoints while delegating implementation.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`
  - `scripts/maintenance/autonomous_evolve.py`
  - `scripts/maintenance/autonomous_evolve_causality.py`
  - `scripts/maintenance/autonomous_evolve_runtime.py`
  - `tests/unit/scripts/test_autonomous_evolve.py`
- `pytest -q tests/unit/scripts/test_autonomous_evolve.py --no-cov`

---

## Migration Notes

- None.
