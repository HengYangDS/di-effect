# Proposal: Standardize Cross-Provider Agent Heartbeats and Telemetry

## Why

As the project moves towards a multi-agent ecosystem, the current lack of a unified heartbeat and
telemetry model leads to unreliable coordination, stale task claims, and poor visibility into
autopilot execution. Standardizing these signals is critical for multi-agent reliability.

---

---

## What Changes

- Introduce `Pulse` model for standardized heartbeats.
- Deliver `TelemetryEvent` stream for structured autopilot observability.
- Implement stale agent detection and self-healing claim resolution in the Control Plane.
- Phases 1-3 of the Coordination Roadmap.

---

## Capabilities

### New Capabilities

- `agent-telemetry`: subject=agent-coordination; reuse=new; primary invariant=Every active agent
  session MUST emit structured telemetry at regular intervals.; reason=Improve coordination
  reliability.; facet:surface=cli; facet:lifecycle=runtime

### Modified Capabilities

- `kernel`: subject=governance-coordination; reuse=extend; change=Add support for Pulse collection
  and stale agent cleanup.; facet:surface=cli; facet:lifecycle=runtime

---

---

## Scope

- Implement standard Pulse and Telemetry models in `di-effect-core`.
- Add heartbeat emission logic to the common agent runtime.
- Update the Control Plane to use unified Pulses for state synchronization.
- Implement stale agent identification logic.

---

## Success Criteria

- Active agents report heartbeats via the new `Pulse` model.
- `board.md` correctly identifies and warns about stale agents.
- Autopilot sessions emit a parsable JSONL telemetry stream.
