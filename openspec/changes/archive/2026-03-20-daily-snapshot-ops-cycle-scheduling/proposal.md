---
id: CHG-20260320-daily-snapshot-ops-cycle-scheduling
status: accepted
owner: unassigned
date: 2026-03-20
summary: Wire work-tracking ops-cycle into daily snapshot scheduling entry with runbook updates.
links:
  spec:
  decision:
ssot_refs: []
---

# Daily snapshot ops-cycle scheduling

---

## Summary

- Extend `run_daily_snapshots` with optional `work-tracking ops-cycle` step switches.
- Ensure this step does not receive unsupported `--evidence-dir` injection.
- Fix fail-fast sequencing so later steps do not run eagerly before earlier failures are checked.
- Add unit coverage for command wiring and fail-fast/continue-on-failure behavior.
- Update runbook and script docs to describe the new schedule-chain usage.

---

## Why

- W3 rollout requires connecting work-tracking reconcile/stability operations to daily scheduling,
  not only standalone manual scripts.

- The schedule entrypoint must remain local-first and provider-decoupled while preserving existing
  optional behavior.

---

## Validation

- `python -m pytest tests/unit/scripts/test_run_daily_snapshots.py tests/unit/scripts/test_run_work_tracking_ops_cycle.py --no-cov`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/run/run_daily_snapshots.py](../../../../scripts/run/run_daily_snapshots.py)
- [tests/unit/scripts/test_run_daily_snapshots.py](../../../../tests/unit/scripts/test_run_daily_snapshots.py)
- docs/ssot/guides/reference/runbooks/02_POLICY_GATES.md
- [scripts/README.md](../../../../scripts/README.md)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md

---

## Spec Delta

- None (execution wiring and documentation alignment update).

---

## Risks

- Low: the new step is opt-in (`--include-work-tracking-ops-cycle`) and covered by unit tests.

---

## Rollback

- Revert `run_daily_snapshots` option and step wiring, and restore updated docs to prior wording.

---

## Migration Notes

- Existing daily snapshot invocations remain unchanged by default.
- To enable integrated scheduling, append `--include-work-tracking-ops-cycle`.

---

## Evidence

- [tests/unit/scripts/test_run_daily_snapshots.py](../../../../tests/unit/scripts/test_run_daily_snapshots.py)
- [tests/unit/scripts/test_run_work_tracking_ops_cycle.py](../../../../tests/unit/scripts/test_run_work_tracking_ops_cycle.py)
