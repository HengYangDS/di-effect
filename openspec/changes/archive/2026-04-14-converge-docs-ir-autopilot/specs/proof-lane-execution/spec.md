# Spec Delta: Proof Lane Execution

## Capability: `proof-lane-execution`

---

## ADDED Requirements

### Requirement: Mandatory Meta-Thinking Self-Repair Cycle

Repository policy gates MUST include a mandatory Meta-Thinking self-repair cycle. Meta-Thinking health scores MUST be reflected in the final policy run status.

#### Scenario: Meta-Thinking Health Gate

- GIVEN a clean repository state
- WHEN `run_policy` executes the Meta-Thinking step
- THEN it MUST return 100% health
- AND permit the transition
