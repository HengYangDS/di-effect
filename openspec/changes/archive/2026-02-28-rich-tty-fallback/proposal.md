---
id: CHG-20260228-rich-tty-fallback
status: accepted
owner: unassigned
date: 2026-02-28
summary: Disable Rich handler when output is non-interactive or when `RICH_DISABLE` is set.
links:
  spec:
  decision:
ssot_refs: []
---

# Rich Console Fallback for Non-TTY Streams

---

## Summary

- Disable Rich handler when output is non-interactive or when `RICH_DISABLE` is set.
- Fall back to stdlib logging to avoid Windows console write errors in captured output.
- Added unit coverage for Rich disable and non-TTY fallback paths.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
