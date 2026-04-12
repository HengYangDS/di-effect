---
id: CHG-20260308-run-policy-module-hierarchy-extraction
status: accepted
owner: unassigned
date: 2026-03-08
summary: Refactored `scripts/run/run_policy.py` into a subdirectory-based module hierarchy under `scripts/run/policy/` to improve responsibility partitioning.
links:
  spec:
  decision:
ssot_refs: []
---

# Run Policy Module Hierarchy Extraction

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
  and re-binding prior private helper names to extracted modules.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [$label](../../../../scripts/run/policy/__init__.py)
- [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
- [scripts/run/policy/change_flags.py](../../../../scripts/run/policy/change_flags.py)
- [scripts/run/policy/targets.py](../../../../scripts/run/policy/targets.py)
- [scripts/run/policy/python_steps.py](../../../../scripts/run/policy/python_steps.py)
- [scripts/run/policy/modes.py](../../../../scripts/run/policy/modes.py)
- [scripts/run/policy/listing.py](../../../../scripts/run/policy/listing.py)
- [scripts/run/policy/execution.py](../../../../scripts/run/policy/execution.py)
- [scripts/run/policy/changes.py](../../../../scripts/run/policy/changes.py)
- `tests/unit/scripts/test_run_policy.py`

---

## Spec Delta

- `run_policy` now uses a layered module tree instead of a flat helper surface,
  while preserving CLI behavior and prior private symbols expected by tests.
- Internal cross-module script access follows policy constraints:

  - only module-level imports across `di_effect_tooling.repo.policy.*`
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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
