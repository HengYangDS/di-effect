# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: global execution capsule reports terminal current-LTS posture

- GIVEN governance and capability readiness slices have landed for current LTS
- AND the archived extraction evidence queue has zero current-LTS actionable slices
- AND the visible terminal queue contains only deferred post-LTS entries
- WHEN the global execution capsule selects the next action
- THEN the capsule MUST set `next_action.kind` to `open-python312-epoch-transition`
- AND it MUST set `next_action.autocontinue_allowed` to true
- AND it MUST set `next_action.requires_human` to false
- AND it MUST expose the deferred post-LTS entry count and selected queued pack candidate in
  bounded machine-readable fields
