---
id: CHG-20260319-work-tracking-ops-cycle-orchestrator
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add unified work-tracking ops-cycle orchestrator for scheduled local runs.
links:
  spec:
  decision:
ssot_refs: []
---

# Work-tracking ops-cycle orchestrator

---

## Summary

- Add `scripts/run/run_work_tracking_ops_cycle.py` as one-cycle orchestrator.
- Compose three existing steps under one entrypoint:
  `run_work_tracking_daily_reconcile`,
  `run_work_tracking_stability_window`,
  `run_work_tracking_master_switch_snapshot`.

- Persist cycle-level `archive/latest/index` report artifacts.
- Add unit tests:
  `tests/unit/scripts/test_run_work_tracking_ops_cycle.py`.

- Update env example and blueprint execution-wave status.

---

## Why

- Current operations had multiple individual entrypoints.
- Scheduled local-first runs need one deterministic command with one summary report.

---

## Validation

- `python -m ruff check scripts/run/run_work_tracking_ops_cycle.py tests/unit/scripts/test_run_work_tracking_ops_cycle.py`
- `python -m pytest -q --no-cov tests/unit/scripts/test_run_work_tracking_ops_cycle.py`
- `python -m scripts.run.run_doc_checks_fast`

---

## Impacted Modules

- [scripts/run/run_work_tracking_ops_cycle.py](../../../../scripts/run/run_work_tracking_ops_cycle.py)
- [tests/unit/scripts/test_run_work_tracking_ops_cycle.py](../../../../tests/unit/scripts/test_run_work_tracking_ops_cycle.py)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md

---

## Spec Delta

- None (operational orchestration extension only).

---

## Risks

- Low: cycle runtime increases when all steps are enabled.
- Low: cycle artifact index growth requires retention policy in long-running setups.

---

## Rollback

- Revert this change set and call the three underlying scripts independently.

---

## Migration Notes

- No migration.
- Existing scripts remain unchanged and can still run standalone.

---

## Evidence

- [var/artifacts/work_tracking/reconcile_daily/index.ndjson](../../../../var/artifacts/work_tracking/reconcile_daily/index.ndjson)
- [var/artifacts/work_tracking/stability_window/index.ndjson](../../../../var/artifacts/work_tracking/stability_window/index.ndjson)
- `var/artifacts/work_tracking/master_switch_drill/index.ndjson`
