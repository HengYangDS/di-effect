# Run Policy Module Hierarchy Extraction

## Date

2026-03-08

---

## Summary

- Refactored `scripts/run/run_policy.py` into a subdirectory-based module
  hierarchy under `scripts/run/policy/` to improve responsibility partitioning.
- Extracted dedicated private-helper modules for:
  - change flags and CLI-change scope
  - target collection (ruff, docs, BOM, py36, markdown)
  - Python quality step appenders
  - mode normalization and governance-stage resolution
  - gate listing emission
  - gate execution and timing
  - changed-only fallback and diff resolution
- Preserved compatibility by keeping `run_policy.py` as the composition root
  and re-binding legacy private helper names to extracted modules.

---

## Impacted Modules

- `scripts/run/run_policy.py`
- `scripts/run/policy/__init__.py`
- `scripts/run/policy/constants.py`
- `scripts/run/policy/change_flags.py`
- `scripts/run/policy/targets.py`
- `scripts/run/policy/python_steps.py`
- `scripts/run/policy/modes.py`
- `scripts/run/policy/listing.py`
- `scripts/run/policy/execution.py`
- `scripts/run/policy/changes.py`
- `tests/unit/scripts/test_run_policy.py`

---

## Spec Delta

- `run_policy` now uses a layered module tree instead of a flat helper surface,
  while preserving CLI behavior and legacy private symbols expected by tests.
- Internal cross-module script access follows policy constraints:
  - only module-level imports across `scripts.run.policy.*`
  - private helper invocation via imported module attributes
  - no `from ... import _private_symbol` usage

---

## Risks

- None.

---

## Validation

- `python -m ruff check scripts/run/run_policy.py scripts/run/policy`
- `python -m pytest --no-cov tests/unit/scripts/test_run_policy.py`
- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`
- `python -m scripts.run.run_policy --mode full`

---

## Migration Notes

- None.
