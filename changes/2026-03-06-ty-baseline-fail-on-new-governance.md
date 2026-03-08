# 2026-03-06 Ty Baseline Fail-on-New Governance

## Date

2026-03-06

---

## Summary

- Added baseline-driven `ty` gating to unblock strict governance convergence
  without masking new type regressions.
- Introduced a tracked `ty` baseline artifact under `rules/lint/baselines/`.
- Updated `run_ty` unit tests to cover baseline-pass and baseline-regression behavior.


**From Scope:**



- Updated runner:
  - `scripts/run/run_ty.py`
- Added baseline artifact:
  - `rules/lint/baselines/ty-baseline.json`
- Updated tests:
  - `tests/unit/scripts/test_run_ty.py`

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

## Migration Notes

- None.
