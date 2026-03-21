# Proposal: Adjust Temporal catchup-window zero semantics

## Intent

Keep scheduler behavior aligned with "disable backfill" intent when `catchup_window_seconds=0` is configured.

---

## Scope

In scope:

- `scripts/maintenance/manage_temporal_schedules.py`
  - Resolve catchup window so non-positive values map to an effectively disabled backfill window.
- `tests/unit/scripts/test_manage_temporal_schedules.py`
  - Update expectations for the catchup-window resolution behavior.

Out of scope:

- Changes to schedule overlap defaults.
- Changes to other Temporal runtime commands.

---

## Approach

Use a minimal resolver update and matching unit-test adjustments so policy gates and runtime behavior remain consistent.
