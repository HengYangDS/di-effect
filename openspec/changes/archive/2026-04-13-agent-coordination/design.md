# Design: Standardized Agent Heartbeats and Telemetry

## Problem

In a multi-agent ecosystem, coordination is brittle without standardized liveness signals. Stale
claims and "zombie" agents go undetected, leading to task deadlocks and poor visibility.

---

---

## Solution

Introduce a unified Pulse model and Telemetry stream.

- `AgentPulse`: Standardized liveness signal including PID and active claims.
- `TelemetryEvent`: Structured event stream (JSONL) for observability.
- `EvidenceSession` integration: Automatic heartbeat and telemetry emission for any agent run.

---

## Architecture

- `di_effect_core.events.agent`: Canonical models.
- `di_effect_tooling.repo.agent_coordination`: Emission and pruning logic.
- `di_effect_tooling.repo.agent_telemetry`: Telemetry stream management.
- `di_effect_cli.agents.state.views.board`: Health-aware projection.
