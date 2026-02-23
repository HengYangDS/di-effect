# Tighten Checkpoint Payload Validation

## Date

2026-02-23

---

## Summary

Centralize checkpoint mapping validation and ensure Postgres payloads parsed from JSON are mappings.
Invalid payloads now raise `TypeError` consistently across checkpoint stores.

---

## Impacted Modules

- `packages/di-effect-data/src/di_effect_data/checkpoints.py`
- `tests/unit/di_effect_data/test_checkpoints.py`

---

## Spec Delta

- None.

---

## Risks

- Invalid JSON payloads in Postgres checkpoints now raise `TypeError` instead of returning raw data.

---

## Validation

- `python -m scripts.run.run_tests --fast --no-coverage`

---

## Migration Notes

- None.
