---
id: CHG-20260227-safe-stream-handler
status: accepted
owner: unassigned
date: 2026-02-27
summary: Add safe stream guards for stdlib logging and CLI emit helpers to ignore invalid stdout flush errors.
links:
  spec:
  decision:
ssot_refs: []
---

# Safe Stream Logging Handler

---

## Summary

- Add safe stream guards for stdlib logging and CLI emit helpers to ignore invalid stdout flush
  errors.

- Keep non-TTY/`RICH_DISABLE` fallback stable while preventing logging error noise.
- Add unit coverage for safe stream handler behavior and CLI emit safeguards.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py)
- [tests/unit/di_effect_stdlib/test_logging_output.py](../../../../tests/unit/di_effect_stdlib/test_logging_output.py)
- packages/di-effect-cli/src/di_effect_cli/output.py
- tests/unit/di_effect_cli/test_output.py

---

## Spec Delta

- None.

---

## Risks

- Logging may silently skip output when stdout is an invalid handle (expected for non-TTY capture).

---

## Validation

- `python -m scripts.run.run_policy`
- `python -m pytest tests/unit/di_effect_stdlib/test_logging_output.py`
- `python -m pytest tests/unit/di_effect_cli/test_output.py`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
