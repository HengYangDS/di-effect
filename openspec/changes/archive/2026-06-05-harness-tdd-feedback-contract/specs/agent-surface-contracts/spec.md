# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Agent Harness Feedback Loops Stay Test-First

Agent-facing harness maps and derived status reports MUST preserve a machine-readable test-first
feedback loop for behavior-changing harness work without creating a new lifecycle authority.

#### Scenario: doctor validates test-first feedback loop rows

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the map MUST include required `feedback_loops` rows
- AND the map MUST include the `test-first-feedback-loop` row
- AND each feedback-loop row MUST carry non-empty intent, failure signal, implementation response,
  refactor signal, and repository proof refs
- AND the doctor MUST fail when the required feedback loop is missing or underspecified

#### Scenario: status report projects feedback-loop posture

- GIVEN the harness surface map includes valid feedback-loop rows
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report summary MUST include `feedback_loop_count`
- AND the JSON report MUST project feedback-loop rows without mutating runtime state
- AND the human-readable status report MUST include the feedback-loop count

#### Scenario: feedback loop does not replace OpenSpec lifecycle

- GIVEN a harness behavior change declares a test-first feedback loop
- WHEN the task is implemented and closed out
- THEN the work MUST still use the existing OpenSpec change lifecycle when repository behavior
  contracts change
- AND the feedback loop MUST remain proof-lane posture rather than a parallel task authority
