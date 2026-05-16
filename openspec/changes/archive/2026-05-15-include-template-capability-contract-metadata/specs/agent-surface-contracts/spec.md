# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional
to the current subject and proof closure.

#### Scenario: profile-template summary names selected capability contract

- GIVEN an agent renders or inspects a shared capability profile template
- WHEN the summary output is emitted
- THEN it MUST include the selected capability contract id as a compact continuation ref
- AND deeper contract details MUST remain in JSON metadata rather than expanded into summary text
