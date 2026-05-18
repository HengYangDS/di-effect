# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: profile check carries compact capability contract ref

- GIVEN an agent checks a shared capability transition profile
- WHEN `di-effect repo transition profile-check --output json` emits a ready or warning payload
- THEN the payload MUST include a compact capability contract ref when a capability pack is selected
- AND the ref MUST include the contract id, runtime-plan boundary, and required profile fields
- AND deeper contract details MUST remain available through catalog, readiness, or profile
  explanation payloads
