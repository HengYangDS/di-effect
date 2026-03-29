---
id: CHG-20260307-policy-runtime-step-env-kernel-followup
status: accepted
owner: unassigned
date: 2026-03-07
summary: Refined policy-step runtime abstraction by moving shared step-env shaping logic into `di_effect_tooling.workflow.policy_runtime`.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy Runtime Step Env Kernel Followup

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

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py)
- [packages/di-effect-tooling/src/di_effect_tooling/workflow/steps.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/steps.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [tests/unit/di_effect_tooling/test_workflow_steps.py](../../../../tests/unit/di_effect_tooling/test_workflow_steps.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
