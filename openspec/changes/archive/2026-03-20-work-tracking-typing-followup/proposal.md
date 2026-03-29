---
id: CHG-20260320-work-tracking-typing-followup
status: accepted
owner: unassigned
date: 2026-03-20
summary: Fix task-adapter typing/docstring issues surfaced by pre-commit ty checks.
links:
  spec:
  decision:
ssot_refs: []
---

# Work-tracking typing followup

---

## Summary

- Refine dictionary payload coercion in `work_tracking.tasks` list-processing paths.
- Add structured helper `_coerce_dict_items` and typed usage in GitLab/YouTrack state loaders.
- Expand helper docstrings to satisfy pydoclint gate.

---

## Why

- A follow-up commit introduced `ty` diagnostics in adapter loops and helper docstrings.
- The gate must be clean before syncing W1/W2 batch to remote.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/di_effect_tooling/test_work_tracking_tasks.py tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py tests/unit/scripts/test_run_work_tracking_state_mirror.py`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)

---

## Spec Delta

- None (typing and lint compliance follow-up).

---

## Risks

- Low: payload coercion changes are internal and covered by existing adapter tests.

---

## Rollback

- Revert the helper coercion/docstring changes in `work_tracking/tasks.py`.

---

## Migration Notes

- No runtime migration required.

---

## Evidence

- [tests/unit/di_effect_tooling/test_work_tracking_tasks.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_tasks.py)
