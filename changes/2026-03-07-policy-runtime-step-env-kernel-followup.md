# Policy Runtime Step Env Kernel Followup

## Date

2026-03-07

---

## Summary

- Refined policy-step runtime abstraction by moving shared step-env shaping logic into
  `di_effect_tooling.workflow.policy_runtime`.
- Normalized `run_policy` wrappers to delegate step build/filter/env decisions to the
  shared kernel without changing CLI behavior.
- Preserved private helper compatibility in `run_policy` for existing tests and
  monkeypatch points.

---

## Impacted Modules

- `packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py`
- `scripts/run/run_policy.py`

---

## Validation

- `python -m ruff check`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py`
  `scripts/run/run_policy.py`
- `python -m pytest --no-cov tests/unit/scripts/test_run_policy.py`
