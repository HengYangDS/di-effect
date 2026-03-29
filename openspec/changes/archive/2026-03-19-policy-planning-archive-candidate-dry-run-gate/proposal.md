---
id: CHG-20260319-policy-planning-archive-candidate-dry-run-gate
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add optional run_policy gate for planning/02 archive-queue dry-run checks.
links:
  spec:
  decision:
ssot_refs: []
---

# policy gate for planning/02 archive queue dry-run

---

## Summary

- Add policy env constant:
  `DI_EFFECT_POLICY_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN`.

- Add optional `run_policy` step:
  `Run planning/02 archive queue dry-run`.

- Wire step command to:
  `python -m scripts.run.run_planning_archive_candidate_queue_dry_run --no-run-gates --report-json var/artifacts/docs/planning_archive_candidate_queue_dry_run.policy.json`.

- Add unit test coverage in `tests/unit/scripts/test_run_policy.py`.

---

## Why

- Allow scheduled or operator-selected policy runs to include planning/02 archive readiness checks.
- Keep queue validation integrated with existing policy-gate orchestration and evidence surfaces.

---

## Validation

- `pytest -q --no-cov tests/unit/scripts/test_run_policy.py tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- tests/unit/scripts/test_run_policy.py

---

## Spec Delta

- None (policy orchestration enhancement).

---

## Risks

- Low: gate is opt-in and non-recursive (`--no-run-gates`), so it does not create policy loop execution.

---

## Rollback

- Revert this change set and disable env toggle usage.

---

## Migration Notes

- Default remains disabled; enable with:
  `DI_EFFECT_POLICY_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN=true`.

---

## Evidence

- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
