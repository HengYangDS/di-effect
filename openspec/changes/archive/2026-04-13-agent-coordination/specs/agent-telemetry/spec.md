# Spec: Agent Telemetry and Coordination

## Purpose

Standardize agent liveness and observability signals to ensure reliable coordination in multi-agent
environments.

---

## ADDED Requirements

### Requirement: Standardized Heartbeat (Pulse)

Active agents MUST emit a standardized AgentPulse heartbeat at least every 300 seconds.

#### Scenario: Pulse Emission

- Given an active agent session
- When it performs a long-running command via EvidenceSession
- Then it MUST emit a pulse file to var/tools/control_plane/pulses/ containing its PID and active
  claims.

### Requirement: Structured Telemetry Stream

Autopilot sessions MUST emit structured TelemetryEvent entries to a JSONL stream.

#### Scenario: Telemetry Capture

- Given an agent emitting messages via EvidenceSession.emit
- When messages are emitted
- Then they MUST be captured as structured JSONL entries in var/tools/control_plane/telemetry/.
