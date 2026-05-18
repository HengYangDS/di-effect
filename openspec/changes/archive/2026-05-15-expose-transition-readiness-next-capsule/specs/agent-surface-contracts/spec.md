# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: transition readiness capsule carries the next implementation slice

- GIVEN a long-running agent needs to continue dual-rail implementation work
- WHEN it invokes `di-effect repo transition readiness --capsule --output json`
- THEN the payload MUST expose the next implementation slice without embedding the full readiness
  payload
- AND it MUST reference validation commands and blocked runtime actions explicitly
- AND deeper readiness details MUST remain available through the full readiness command
