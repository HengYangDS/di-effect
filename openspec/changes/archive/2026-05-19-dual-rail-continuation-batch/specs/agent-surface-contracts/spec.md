# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agentic execution contexts MUST be serializable, bounded, and layered so agents can continue work
without loading full chat history.

#### Scenario: global execution capsule carries a design-prep absorption batch

- GIVEN governance and capability readiness slices have landed for current LTS
- WHEN the global execution capsule selects a design-prep queue slice as the next action
- THEN the selected design-prep ref MUST include one bounded absorption batch with entry count,
  report ref, resolution policy ref, suggested task branch, preview paths, and omitted count
- AND the batch MUST declare that it does not mutate or delete the retained design-prep worktree
- AND detailed design-prep history MUST remain behind machine-readable report refs instead of
  expanded into capsule summary text
