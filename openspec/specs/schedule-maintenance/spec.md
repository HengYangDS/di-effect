# Schedule Maintenance Specification

---

## Purpose

Runtime schedule semantics and maintenance operations.

---

## Requirements

### Requirement: Temporal Schedule Catchup Window Zero Disables Backfill

Temporal schedule maintenance MUST treat non-positive catchup-window values as an explicit request to disable backfill.

#### Scenario: Zero catchup window disables backfill

- GIVEN a schedule configuration with `catchup_window_seconds=0`
- WHEN [`scripts/maintenance/manage_temporal_schedules.py`](../../../scripts/maintenance/manage_temporal_schedules.py)
  resolves the catchup window

- THEN it MUST map the value to disabled backfill semantics
- AND the command MUST avoid creating an effective positive backfill window

#### Scenario: Positive catchup window still backfills

- GIVEN a schedule configuration with a positive catchup window
- WHEN the resolver runs
- THEN the positive value MUST remain in effect
- AND existing overlap or trigger behavior MUST remain unchanged
