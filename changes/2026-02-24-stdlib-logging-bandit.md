# Stdlib Logging Bandit Cleanup

## Date

2026-02-24

---

## Summary

- Replace try/except/pass blocks in stdlib logging with explicit fallbacks to satisfy Bandit.

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/logging/formatting.py`
- `packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py`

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

## Migration Notes

- None.
