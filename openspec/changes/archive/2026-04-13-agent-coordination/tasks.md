# Tasks: Standardize Cross-Provider Agent Heartbeats and Telemetry

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-13

---

## Completed Work

---

## Implementation

### Phase 1: Pulse Foundation

- [x] Define `Pulse` data model in `di-effect-core` with pid, stage, and timestamp.
- [x] Implement local Pulse collector in `di-effect-tooling`.
- [x] Refactor common agent runtime to emit standard Pulses.

### Phase 2: Reliability Layer

- [x] Implement stale agent detection logic (threshold-based).
- [x] Add 'Recover' or 'Clean' logic to the Control Plane for stale claims.
- [x] Update `board.md` projection to display agent health status.

### Phase 3: Telemetry Stream

- [x] Define structured `TelemetryEvent` model (JSONL friendly).
- [x] Implement autopilot telemetry sink in `di-effect-tooling`.
