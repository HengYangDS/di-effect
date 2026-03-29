---
id: CHG-20260224-stdlib-logging-bandit
status: accepted
owner: unassigned
date: 2026-02-24
summary: Replace try/except/pass blocks in stdlib logging with explicit fallbacks to satisfy Bandit.
links:
  spec:
  decision:
ssot_refs: []
---

# Stdlib Logging Bandit Cleanup

---

## Summary

- Replace try/except/pass blocks in stdlib logging with explicit fallbacks to satisfy Bandit.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/logging/formatting.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/logging/formatting.py)
- [packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py)

---

## Spec Delta

- No spec change; security lint cleanup.

---

## Risks

- Minimal: fallback behavior preserved.

---

## Validation

- `python -m scripts.run.run_bandit`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
