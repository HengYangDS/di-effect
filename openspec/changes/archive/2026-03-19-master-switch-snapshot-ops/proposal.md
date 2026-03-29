---
id: CHG-20260319-master-switch-snapshot-ops
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add recurring archive wrapper for master-switch drill and publish runbook.
links:
  spec:
  decision:
ssot_refs: []
---

# Master-switch snapshot operations

---

## Summary

- Add recurring snapshot wrapper script:
  `scripts/run/run_work_tracking_master_switch_snapshot.py`.

- The wrapper runs one `run_work_tracking_master_switch_drill`, then writes:
  archive report (`archive/master_switch_drill.<run_id>.json`),
  stable latest report (`latest.json`),
  and append-only history index (`index.ndjson`).

- Add unit coverage for archive/index and non-zero propagation:
  `tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py`.

- Add operator-facing runbook doc:
  `docs/local-first-decoupling-blueprint/bp-011-p4-master-switch-snapshot-runbook.md`.

- Update blueprint index to include the new P4 snapshot runbook.

---

## Why

- Live drill evidence exists, but recurring operations need stable retention,
  trend-friendly indexing, and one standard periodic entrypoint.

---

## Validation

- `python -m ruff check scripts/run/run_work_tracking_master_switch_snapshot.py tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py`
- `python -m pytest -q --no-cov tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py`
- `python -m scripts.run.run_doc_checks_fast`

---

## Impacted Modules

- [scripts/run/run_work_tracking_master_switch_snapshot.py](../../../../scripts/run/run_work_tracking_master_switch_snapshot.py)
- [tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py](../../../../tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py)
- docs/local-first-decoupling-blueprint/README.md
- docs/local-first-decoupling-blueprint/bp-011-p4-master-switch-snapshot-runbook.md

---

## Spec Delta

- None (operational wrapper and runbook alignment only)

---

## Risks

- Low: recurring snapshots increase artifact volume under `var/artifacts/work_tracking/master_switch_drill`.
- Low: index file growth requires periodic archival/rotation in long-running environments.

---

## Rollback

- Revert this change set and fall back to direct execution of
  `python -m scripts.run.run_work_tracking_master_switch_drill`.

---

## Migration Notes

- No data migration required.
- Existing drill outputs remain compatible; snapshot wrapper only adds archive/latest/index conventions.

---

## Evidence

- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json)
- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json)
- [var/artifacts/work_tracking/master_switch_drill/switch_youtrack/policy.live.json](../../../../var/artifacts/work_tracking/master_switch_drill/switch_youtrack/policy.live.json)
