# Delta for Quality

---

## ADDED Requirements

### Requirement: Opportunity Sync Full-Chain Verification

Opportunity sync pipelines MUST be validated through a full collect→score→select→sync→verify cycle before declaring run-mode operational readiness.

#### Scenario: Refactor and skill opportunity sync via control-plane

- GIVEN a restored gate baseline after P0 recovery
- WHEN the operator runs `sync_refactor_opportunity_tasks --work-provider control_plane --apply`
- THEN at least one opportunity MUST be successfully created in the control-plane
- AND the output artifact MUST report apply=True with failed_count=0

### Requirement: Multi-Agent Shared State Isolation

Multi-agent coordination MUST maintain claim isolation when multiple agents operate concurrently on the shared control-plane state.

#### Scenario: Dual-agent parallel claim and release

- GIVEN two agents with distinct AGENT_ID values
- WHEN both agents claim different tasks concurrently
- THEN the board MUST render each agent's claim independently
- AND releasing one agent's claim MUST NOT affect the other agent's claim
