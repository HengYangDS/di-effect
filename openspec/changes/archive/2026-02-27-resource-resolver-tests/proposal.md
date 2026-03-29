---
id: CHG-20260227-resource-resolver-tests
status: accepted
owner: unassigned
date: 2026-02-27
summary: Added unit coverage for resource resolver path handling and pack source normalization.
links:
  spec:
  decision:
ssot_refs: []
---

# Resource Resolver Tests

---

## Summary

- Added unit coverage for resource resolver path handling and pack source normalization.
- Treat invalid pack source payloads as empty rather than raising.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py)
- [tests/unit/di_effect_stdlib/test_resources.py](../../../../tests/unit/di_effect_stdlib/test_resources.py)

---

## Spec Delta

- None.

---

## Risks

- Low; invalid pack sources now resolve to empty instead of raising.

---

## Validation

- python -m pytest tests/unit/di_effect_stdlib/test_resources.py -q --no-cov

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
