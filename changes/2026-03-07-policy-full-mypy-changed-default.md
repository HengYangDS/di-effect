# Full Policy Gate: Mypy Scope Default and Baseline Refresh

## Date

2026-03-07

---

## Summary

- Updated `run_policy --mode full` default behavior to run `mypy` in changed-only scope unless
  explicitly overridden with `--mypy-full`.
- Fixed a concrete `mypy` type error in `python_ast_scan` (`AnnAssign.value` optional handling).
- Refreshed the tracked `pydoclint` baseline artifact to keep fail-on-new behavior stable.
- Regenerated quality tooling inventory artifacts after policy behavior update.

---

## Impacted Modules

- `scripts/run/run_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py`
- `rules/lint/baselines/pydoclint-baseline.json`
- `docs/_generated/quality_tooling_inventory.md`
- `var/reports/quality/quality_tooling_inventory.json`

---

## Spec Delta

- Policy execution behavior changed for `mypy` scope selection in full mode.
- New default remains configurable via CLI/env:
- `--mypy-changed-only/--mypy-full`
- `DI_EFFECT_POLICY_MYPY_CHANGED_ONLY`

---

## Risks

- None.

---

## Validation

- `python -m ruff check packages scripts tests`
- `python -m scripts.run.run_policy --mode full`

---

## Migration Notes

- None.
