---
id: CHG-20260224-error-semantics-alignment
status: accepted
owner: unassigned
date: 2026-02-24
summary: Aligned IO manager registration helpers and observability contracts to raise AttributeError for missing interface methods via require_callable.
links:
  spec:
  decision:
ssot_refs: []
---

# Adapter Error Semantics Alignment

---

## Summary

- Aligned IO manager registration helpers and observability contracts to raise AttributeError for
  missing interface methods via require_callable.

- Kept TypeError for invalid manifest types.
- Hardened key display formatting to fall back on DepKey-like objects during error reporting.
- Expanded require_callable lint coverage to include contract helpers.
- Updated unit tests for the revised exception semantics.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-data/src/di_effect_data/streaming.py](../../../../packages/di-effect-data/src/di_effect_data/streaming.py)
- [packages/di-effect-data/src/di_effect_data/memmap/io.py](../../../../packages/di-effect-data/src/di_effect_data/memmap/io.py)
- [packages/di-effect-core/src/di_effect_core/keys/identity.py](../../../../packages/di-effect-core/src/di_effect_core/keys/identity.py)
- [packages/di-effect-observability/src/di_effect_observability/contracts.py](../../../../packages/di-effect-observability/src/di_effect_observability/contracts.py)
- [scripts/checks/check_require_callable.py](../../../../scripts/checks/check_require_callable.py)
- [tests/unit/di_effect_data/test_streaming.py](../../../../tests/unit/di_effect_data/test_streaming.py)
- [tests/unit/di_effect_data/test_memmap.py](../../../../tests/unit/di_effect_data/test_memmap.py)
- [tests/unit/di_effect_observability/test_manifest.py](../../../../tests/unit/di_effect_observability/test_manifest.py)

---

## Spec Delta

- None.

---

## Risks

- Low: callers that relied on TypeError for missing methods now receive AttributeError.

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
