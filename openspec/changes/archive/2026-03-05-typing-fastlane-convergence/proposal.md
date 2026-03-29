---
id: CHG-20260305-typing-fastlane-convergence
status: accepted
owner: unassigned
date: 2026-03-05
summary: Fixed `di-effect-compat` typing compatibility guards so changed-file `mypy` and `ty` checks pass together.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-05 Typing Fastlane Convergence

---

## Summary

- Fixed `di-effect-compat` typing compatibility guards so changed-file `mypy` and
  `ty` checks pass together.

- Tightened `ci-strict-fastlocal` by removing `mypy` and `ty` from `SKIP`,
  keeping only heavy doc/external lanes skipped.

- Restored fastlane policy compliance by recording the required spec delta for code changes.

**From Scope:**

- Updated compat modules:

  - [packages/di-effect-compat/src/di_effect_compat/dispatch.py](../../../../packages/di-effect-compat/src/di_effect_compat/dispatch.py)
  - [packages/di-effect-compat/src/di_effect_compat/metadata.py](../../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)

- Updated CI entrypoint:

  - `justfile` (`ci-strict-fastlocal` recipe)

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- Compat fallback imports now use runtime module loading where optional dependencies may be absent,
  preserving runtime behavior while satisfying static type analyzers.

- Fast local strict lane now enforces incremental typing checks (`mypy`, `ty`)
  instead of globally bypassing them.

- Governance contract remains incremental-first:
  heavy prose checks stay skipped in fastlane, while Python quality regressions fail early.

---

## Risks

- None.

---

## Validation

- `python -m scripts.run.run_ty packages/di-effect-compat/src/di_effect_compat/dispatch.py packages/di-effect-compat/src/di_effect_compat/metadata.py`
- `python -m scripts.run.run_mypy --no-daemon packages/di-effect-compat`
- `just ci-strict-fastlocal`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
