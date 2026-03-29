---
id: CHG-20260319-policy-non-semantic-naming-gate
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add run_policy gate to block non-semantic naming tokens in file names and OpenSpec change folder slugs.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy non-semantic naming gate

---

## Summary

- Add `scripts.checks.check_non_semantic_naming`.
- Block opaque tokens in file names:
  `planningNN`, `pN-pM`, `pNpM`.

- Block the same opaque tokens in OpenSpec change folder slugs under `openspec/changes/<slug>/`.
- Wire the checker into `run_policy` with env switch:
  `DI_EFFECT_POLICY_NON_SEMANTIC_NAMING`.

- Enable this gate by default to prevent new non-semantic naming residue.

---

## Why

- Prevent recurrence of opaque names like `planning02` and `p5-p6`.
- Keep active governance records and scripts semantically readable and reviewable.
- Enforce naming hygiene early in fast changed-only policy runs.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_check_non_semantic_naming.py tests/unit/scripts/test_run_policy.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/checks/check_non_semantic_naming.py](../../../../scripts/checks/check_non_semantic_naming.py)
- [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [tests/unit/scripts/test_check_non_semantic_naming.py](../../../../tests/unit/scripts/test_check_non_semantic_naming.py)
- tests/unit/scripts/test_run_policy.py

---

## Spec Delta

- None (policy gate extension for naming governance).

---

## Risks

- Low: scope is constrained to file names and OpenSpec change folder slugs; markdown body content is not blocked.

---

## Rollback

- Set `DI_EFFECT_POLICY_NON_SEMANTIC_NAMING=false` or revert this change set.

---

## Migration Notes

- For existing historical files with opaque tokens, migrate names in dedicated cleanup waves;
  this gate only prevents new residue from being introduced.

---

## Evidence

- [tests/unit/scripts/test_check_non_semantic_naming.py](../../../../tests/unit/scripts/test_check_non_semantic_naming.py)
- `tests/unit/scripts/test_run_policy.py`
