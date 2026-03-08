# Policy Runtime Step Env Kernel Followup

## Date

2026-03-07

---

## Summary

- Refined policy-step runtime abstraction by moving shared step-env shaping logic into
  `di_effect_tooling.workflow.policy_runtime`.
- Normalized `run_policy` wrappers to delegate step build/filter/env decisions to the
  shared kernel without changing CLI behavior.
- Extended `di_effect_tooling.workflow.steps` with a record-producing step runner and
  reused it in `run_agentic_workflow` to remove script-local command-loop duplication.
- Preserved private helper compatibility in `run_policy` for existing tests and
  monkeypatch points.

---

## Impacted Modules

- `packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py`
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/steps.py`
- `scripts/run/run_policy.py`
- `scripts/run/run_agentic_workflow.py`
- `tests/unit/di_effect_tooling/test_workflow_steps.py`

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/steps.py`
  `scripts/run/run_policy.py`
  `scripts/run/run_agentic_workflow.py`
  `tests/unit/di_effect_tooling/test_workflow_steps.py`
- `python -m pytest --no-cov tests/unit/scripts/test_run_policy.py`
- `python -m pytest --no-cov`
  `tests/unit/di_effect_tooling/test_workflow_steps.py`
  `tests/unit/scripts/test_run_agentic_workflow.py`

---

## Migration Notes

- None.
