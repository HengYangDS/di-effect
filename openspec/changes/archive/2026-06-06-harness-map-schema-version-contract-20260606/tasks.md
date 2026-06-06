# Tasks: Harness Map Schema Version Contract

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-06

---

## Change Preparation

- [x] Create active OpenSpec change.
- [x] Add failing tests for stale map schema version and status-report projection.

## Implementation

- [x] Advance the harness map schema constant and checked map payload to v3.
- [x] Project `map_schema_version` in the status report and render it in human output.
- [x] Update live OpenSpec status-report schema assertions to v12.

## Validation

- [x] Run focused harness map/status/CLI tests.
- [x] Run `di-effect repo check governance agent-harness`.
- [x] Run OpenSpec validation and live-spec diff checks.
- [x] Run closeout policy checks before task closeout.

## Closeout Note

Archived after focused harness, OpenSpec, and closeout policy validation.
