---
id: CHG-20260319-cutover-stage-master-switch-snapshot-gate
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add optional cutover-stage gate for recurring master-switch snapshots.
links:
  spec:
  decision:
ssot_refs: []
---

# Cutover-stage master-switch snapshot gate

---

## Summary

- Extend `scripts/maintenance/run_cutover_stage_rollout.py` with optional
  `master-switch snapshot gate` in `operational_closeout`.

- Add env contract `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT*` to control
  providers, env overlay, drift/readiness semantics, and archive/latest/index paths.

- Add unit coverage in `tests/unit/scripts/test_run_cutover_stage_rollout.py`
  for default-disabled and enabled command synthesis behavior.

- Update env example and execution-wave status doc to reflect the new gate.

---

## Why

- `cutover stage` already supports stability and drill gates.
- Snapshot gate closes the operational evidence gap by producing recurring
  archive/latest/index artifacts from the same rollout entrypoint.

---

## Validation

- `python -m ruff check scripts/maintenance/run_cutover_stage_rollout.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m pytest -q --no-cov tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.run.run_doc_checks_fast`

---

## Impacted Modules

- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md

---

## Spec Delta

- None (operational gate extension only).

---

## Risks

- Low: enabling snapshot gate extends closeout duration.
- Low: archive/index artifacts grow over time and need retention policy.

---

## Rollback

- Revert this change set or keep
  `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT=false`.

---

## Migration Notes

- No migration required.
- Default remains disabled; existing rollout behavior unchanged until opt-in.

---

## Evidence

- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json)
- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json)
