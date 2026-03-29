---
id: CHG-20260225-file-uri-normalization
status: accepted
owner: unassigned
date: 2026-02-25
summary: Normalize file URI resolution for Windows paths.
links:
  spec:
  decision:
ssot_refs: []
---

# File URI Path Normalization (Windows)

---

## Summary

- Normalize file URI resolution for Windows paths.
- Stabilize SQL runner file URI handling in tests.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py)

---

## Spec Delta

- None.

---

## Risks

- None; normalization is limited to file URI parsing.

---

## Validation

```bash
python -m scripts.run.run_tests --no-coverage --no-report --skip-registry-sync -- \
  tests/unit/di_effect_db/test_sql.py \
  tests/unit/di_effect_db/test_dolphindb.py \
  tests/unit/di_effect_data/test_script_registry.py \
  tests/unit/di_effect_data/test_pipeline.py \
  tests/unit/di_effect_data/test_metadata.py \
  tests/unit/di_effect_data/test_io_spec.py \
  tests/unit/di_effect_dataeng/test_io_connectors.py
```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
