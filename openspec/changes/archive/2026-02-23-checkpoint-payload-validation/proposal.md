---
id: CHG-20260223-checkpoint-payload-validation
status: accepted
owner: unassigned
date: 2026-02-23
summary: Centralize checkpoint mapping validation and ensure Postgres payloads parsed from JSON are mappings.
links:
  spec:
  decision:
ssot_refs: []
---

# Tighten Checkpoint Payload Validation

---

## Summary

Centralize checkpoint mapping validation and ensure Postgres payloads parsed from JSON are mappings.
Invalid payloads now raise `TypeError` consistently across checkpoint stores.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-data/src/di_effect_data/checkpoints.py](../../../../packages/di-effect-data/src/di_effect_data/checkpoints.py)
- [tests/unit/di_effect_data/test_checkpoints.py](../../../../tests/unit/di_effect_data/test_checkpoints.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
