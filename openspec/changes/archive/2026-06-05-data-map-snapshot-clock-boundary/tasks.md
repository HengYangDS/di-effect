# Tasks: Data Map Snapshot Clock Boundary

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-06

---

## Change Preparation

- [x] 0.1 Confirm data-map snapshot builder already accepts `snapshot_time`.
- [x] 0.2 Create OpenSpec change `data-map-snapshot-clock-boundary`.

## Implementation

- [x] 1.1 Pass a core-clock UTC timestamp into data-map snapshot generation.
- [x] 1.2 Add deterministic generation coverage with `FrozenClock`.

## Validation

- [x] 2.1 Run focused data-map generation and snapshot tests.
- [x] 2.2 Run formatting, linting, type checks, and OpenSpec validation.
- [x] 2.3 Archive the OpenSpec change and close out the task worktree.
