# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: execution capsule carries promotion-readiness refs

- GIVEN the global execution capsule is emitted for agent continuation
- WHEN strict promotion readiness has not been proven in the current state
- THEN the capsule MUST include a bounded `promotion_readiness` ref with status, ready flag, blocker
  count, bounded blocker ids, required actions, and artifact graph entry count
- AND the capsule summary MUST expose the promotion-readiness status without embedding full command
  output
- AND deeper proof details MUST remain behind the promotion-readiness command ref
