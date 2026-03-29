---
id: CHG-20260224-compat-optional-tests
status: accepted
owner: unassigned
date: 2026-02-24
summary: Added unit coverage for di_effect_compat optional helpers and documented OptionalProxy accessors.
links:
  spec:
  decision:
ssot_refs: []
---

# Compat Optional Tests and Baseline Update

---

## Summary

Added unit coverage for di_effect_compat optional helpers and documented OptionalProxy accessors.
Updated the pydoclint baseline to drop resolved violations. Aligned public API inventory skip list
with shared path scan defaults.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-compat/src/di_effect_compat/optional.py](../../../../packages/di-effect-compat/src/di_effect_compat/optional.py)
- [tests/unit/di_effect_compat/test_optional.py](../../../../tests/unit/di_effect_compat/test_optional.py)
- rules/lint/baselines/pydoclint-baseline.json
- [scripts/run/run_public_api_inventory.py](../../../../scripts/run/run_public_api_inventory.py)

---

## Spec Delta

- No runtime API changes; test coverage and lint baselines updated.

---

## Risks

- Low; coverage changes only.

---

## Validation

- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
