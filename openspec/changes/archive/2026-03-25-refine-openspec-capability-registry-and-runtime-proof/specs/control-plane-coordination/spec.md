# Delta for Control Plane Coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Multi-Agent Shared State Isolation

Multi-agent coordination MUST maintain claim isolation when multiple agents operate concurrently on the shared control-plane state.

#### Scenario: Dual-agent parallel claim and release

- GIVEN two agents with distinct AGENT_ID values
- WHEN both agents claim different tasks concurrently
- THEN the board MUST render each agent's claim independently
- AND releasing one agent's claim MUST NOT affect the other agent's claim

______________________________________________________________________

## REMOVED Requirements

### Requirement: Provider-Neutral Agent Defaults

- Reason: backend-neutral runtime identifiers and artifact roots are an agent-surface ownership concern rather than a control-plane state or mastership concern.
- Migration: use `agent-surface-contracts` for backend-neutral agent-default requirements.
