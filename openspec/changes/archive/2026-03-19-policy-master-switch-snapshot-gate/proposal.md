---
id: CHG-20260319-policy-master-switch-snapshot-gate
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add optional policy gate for recurring master-switch snapshot runs.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy master-switch snapshot gate

---

## Summary

- Add optional `run_policy` gate to execute
  `scripts.run.run_work_tracking_master_switch_snapshot`.

- Expose full env contract via `scripts/run/policy/constants.py` and
  `.config/env/tools/.env.tools.example`.

- Add unit coverage in `tests/unit/scripts/test_run_policy.py` for command
  composition and gate activation behavior.

- Update execution-wave status doc for the new periodic evidence path.

---

## Why

- Existing `master-switch drill` gate covers one-shot rehearsal.
- Operations also need a periodic snapshot lane that always writes
  archive/latest/index artifacts for trend tracking and audit.

---

## Validation

- `python -m ruff check scripts/run/run_policy.py scripts/run/policy/constants.py tests/unit/scripts/test_run_policy.py`
- `python -m pytest -q --no-cov tests/unit/scripts/test_run_policy.py`
- `python -m scripts.run.run_doc_checks_fast`

---

## Impacted Modules

- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
- tests/unit/scripts/test_run_policy.py
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md

---

## Spec Delta

- None (policy orchestration extension only).

---

## Risks

- Low: enabling snapshot gate can increase policy execution time.
- Low: index/archive paths must be rotated in long-running environments.

---

## Rollback

- Revert this change set or set
  `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT=false`.

---

## Migration Notes

- Default remains disabled; existing policy behavior unchanged until opt-in.
- Recommended for scheduled mode or periodic local governance runs.

---

## Evidence

- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json)
- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json)
