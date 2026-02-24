# Adapter Error Semantics Alignment

## Date

2026-02-24

---

## Summary

- Aligned IO manager registration helpers and observability contracts to raise AttributeError for
  missing interface methods via require_callable.
- Kept TypeError for invalid manifest types.
- Hardened key display formatting to fall back on DepKey-like objects during error reporting.
- Expanded require_callable lint coverage to include contract helpers.
- Updated unit tests for the revised exception semantics.

---

## Impacted Modules

- `packages/di-effect-data/src/di_effect_data/streaming.py`
- `packages/di-effect-data/src/di_effect_data/memmap/io.py`
- `packages/di-effect-core/src/di_effect_core/keys/identity.py`
- `packages/di-effect-observability/src/di_effect_observability/contracts.py`
- `scripts/checks/check_require_callable.py`
- `tests/unit/di_effect_data/test_streaming.py`
- `tests/unit/di_effect_data/test_memmap.py`
- `tests/unit/di_effect_observability/test_manifest.py`

---

## Spec Delta

- None.

---

## Risks

- Low: callers that relied on TypeError for missing methods now receive AttributeError.

---

## Validation

```bash
python -m scripts.run.run_tests --no-coverage --no-report --skip-registry-sync -- \
  tests/unit/di_effect_data/test_streaming.py \
  tests/unit/di_effect_data/test_memmap.py \
  tests/unit/di_effect_observability/test_manifest.py
```

---

## Migration Notes

- None.
