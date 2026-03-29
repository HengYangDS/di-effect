---
id: CHG-20260319-cutover-stage-master-switch-gate-restore
status: accepted
owner: unassigned
date: 2026-03-19
summary: Restore optional master-switch gate wiring in cutover stage rollout.
links:
  spec:
  decision:
ssot_refs: []
---

# Restore cutover-stage master-switch gate

---

## Summary

- Restore optional `master-switch drill gate` wiring in
  `scripts/maintenance/run_cutover_stage_rollout.py`.

- Reintroduce `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH*` env contract parsing and
  command assembly for `run_work_tracking_master_switch_drill`.

- Add/refresh unit coverage in
  `tests/unit/scripts/test_run_cutover_stage_rollout.py` for:
  default-disabled behavior and enabled-command composition.

- Update tools env example and execution-wave status doc to match runtime behavior.

---

## Why

- Cutover stage rollout should support optional master-switch rehearsal at
  `operational_closeout`; this was previously available and got dropped.

- Restoring the gate keeps staged cutover acceptance and policy docs aligned.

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

- None (restores existing operational contract and env toggles).

---

## Risks

- Low: enabling the gate in strict mode can fail cutover rollout when credentials
  or provider readiness are missing.

- Low: additional gate increases closeout stage duration.

---

## Rollback

- Revert this change set to remove cutover-stage master-switch gate wiring.

---

## Migration Notes

- No data migration.
- Existing env files can opt in by setting
  `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH=true`.

---

## Evidence

- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json)
- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json)
