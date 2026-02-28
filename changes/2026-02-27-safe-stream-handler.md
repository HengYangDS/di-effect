# Safe Stream Logging Handler

## Date

2026-02-27

---

## Summary

- Add safe stream guards for stdlib logging and CLI emit helpers to ignore invalid stdout flush
  errors.
- Keep non-TTY/`RICH_DISABLE` fallback stable while preventing logging error noise.
- Add unit coverage for safe stream handler behavior and CLI emit safeguards.

---

## Impacted Modules

- packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py
- tests/unit/di_effect_stdlib/test_logging_output.py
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

## Migration Notes

- None.
