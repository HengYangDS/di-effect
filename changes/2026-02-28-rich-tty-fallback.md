# Rich Console Fallback for Non-TTY Streams

## Date

2026-02-28

---

## Summary

- Disable Rich handler when output is non-interactive or when `RICH_DISABLE` is set.
- Fall back to stdlib logging to avoid Windows console write errors in captured output.
- Added unit coverage for Rich disable and non-TTY fallback paths.

---

## Impacted Modules

- packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py

---

## Spec Delta

- None.

---

## Risks

- Rich styling is skipped in non-TTY contexts; output remains plain.

---

## Validation

- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Migration Notes

- None.
