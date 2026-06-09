# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context capsules MUST carry only the current decision-relevant hotset by default:
current goal, subject or slice, owner surface, proof or evidence refs, next action, blockers,
allowed path boundaries, validation commands, and deep-context refs.

#### Scenario: global execution capsule combines continuation surfaces

- GIVEN a long-running agent needs to continue repository implementation after prior local slices
  have closed
- WHEN it invokes `di-effect repo autonomy execution-capsule --output json`
- THEN the payload MUST include compact coordination status, governance readiness, capability
  readiness, and extraction queue refs
- AND coordination attention MUST block autocontinuation before any implementation slice is selected
- AND the payload MUST expose one selected next action authority
- AND deeper coordination, readiness, capability-readiness, and extraction corpus details MUST remain
  available through referenced commands instead of embedded full reports
