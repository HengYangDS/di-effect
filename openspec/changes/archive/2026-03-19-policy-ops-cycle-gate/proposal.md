---
id: CHG-20260319-policy-ops-cycle-gate
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add optional run_policy gate for unified work-tracking ops cycle.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy ops-cycle gate

---

## Summary

- Extend `scripts/run/run_policy.py` with optional gate:
  `Run work-tracking ops cycle`.

- Add env contract keys in `scripts/run/policy/constants.py` for
  `DI_EFFECT_POLICY_WORK_TRACKING_OPS_*`.

- Add unit coverage in `tests/unit/scripts/test_run_policy.py` for command
  synthesis of the new gate.

- Update tools env example and execution-wave status doc.

---

## Why

- `run_work_tracking_ops_cycle` already provides one deterministic operations command.
- Policy mode needs optional native wiring to schedule this command as a gate.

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

- Low: ops-cycle gate may increase policy execution duration when enabled.
- Low: misconfigured source/target providers can fail the new gate in strict profiles.

---

## Rollback

- Revert this change set or set
  `DI_EFFECT_POLICY_WORK_TRACKING_OPS_CYCLE=false`.

---

## Migration Notes

- Default remains disabled; no behavior change until opt-in.
- Recommended for scheduled policy runs in local-first operations.

---

## Evidence

- [var/artifacts/work_tracking/ops_cycle/index.ndjson](../../../../var/artifacts/work_tracking/ops_cycle/index.ndjson)
- [var/artifacts/work_tracking/reconcile_daily/index.ndjson](../../../../var/artifacts/work_tracking/reconcile_daily/index.ndjson)
