# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: readiness capsule carries capability contract refs

- GIVEN an agent continues the capability-pack-generalization slice from a readiness capsule
- WHEN it invokes `di-effect repo transition readiness --capsule --rail capability --output json`
- THEN each capability pack ref MUST include the capability-pack contract id
- AND it MUST include the runtime-plan boundary and required authoring fields
- AND deeper manifest details MUST remain available through the full catalog and readiness commands
