---
id: CHG-20260308-refactor-task-sync-stale-prune
status: accepted
owner: unassigned
date: 2026-03-08
summary: Extended refactor task sync with optional stale-task pruning flags (--prune-stale/--no-prune-stale).
links:
  spec:
  decision:
ssot_refs: []
---

# Refactor Task Sync Stale-Prune

---

## Summary

- Extended refactor task sync with optional stale-task pruning:
  `--prune-stale/--no-prune-stale`.

- When enabled, the sync now plans `close` actions for open
  `refactor-evolution` tasks whose opportunity ids are no longer present in the
  latest discovery output.

- Added deterministic diagnostics for stale planning:

  - `stale_candidates_total`
  - `stale_planned`

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/sync_refactor_opportunity_tasks.py](../../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)
- [tests/unit/scripts/test_sync_refactor_opportunity_tasks.py](../../../../tests/unit/scripts/test_sync_refactor_opportunity_tasks.py)

---

## Spec Delta

- Refactor opportunity sync supports a new lifecycle operation:

  - `close` (implemented via legacy control-plane v2 move to `done`)

- Sync inputs now include:

  - `prune_stale` flag (default `false`)

- Planning now distinguishes active opportunity-backed tasks from stale open
  tasks under the managed prefix/scope and can prune stale tasks when enabled.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`

  - [scripts/maintenance/sync_refactor_opportunity_tasks.py](../../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)
  - [tests/unit/scripts/test_sync_refactor_opportunity_tasks.py](../../../../tests/unit/scripts/test_sync_refactor_opportunity_tasks.py)

- `python -m pytest tests/unit/scripts/test_sync_refactor_opportunity_tasks.py -q --no-cov`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
