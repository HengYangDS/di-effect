---
id: CHG-20260306-ty-baseline-fail-on-new-governance
status: accepted
owner: unassigned
date: 2026-03-06
summary: Added baseline-driven `ty` gating to unblock strict governance convergence without masking new type regressions.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-06 Ty Baseline Fail-on-New Governance

---

## Summary

- Added baseline-driven `ty` gating to unblock strict governance convergence
  without masking new type regressions.

- Introduced a tracked `ty` baseline artifact under `rules/lint/baselines/`.
- Updated `run_ty` unit tests to cover baseline-pass and baseline-regression behavior.

**From Scope:**

- Updated runner:

  - [scripts/run/run_ty.py](../../../../scripts/run/run_ty.py)

- Added baseline artifact:

  - `rules/lint/baselines/ty-baseline.json`

- Updated tests:

  - [tests/unit/scripts/test_run_ty.py](../../../../tests/unit/scripts/test_run_ty.py)

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- `run_ty` now supports:

  - `--baseline`
  - `--refresh-baseline`
  - `--fail-on-new/--warn-only`

- Default behavior is now fail-on-new against tracked baseline, not fail-on-history.
- `ty` output is normalized via concise format to produce stable baseline fingerprints.

---

## Risks

- None.

---

## Validation

- `python -m pytest --no-cov tests/unit/scripts/test_run_ty.py`
- `python -m scripts.run.run_ty --refresh-baseline packages`
- `python -m scripts.run.run_ty packages`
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
