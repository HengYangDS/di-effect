# agent-surface-contracts Spec Delta

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing command surfaces MUST emit compact, machine-readable continuation payloads rather than
long historical prompts. These payloads MUST keep detailed proof, extraction corpus, coordination,
and runtime evidence behind stable command or artifact refs, and they MUST distinguish fresh
evidence from stale local state.

#### Scenario: global execution capsule combines continuation surfaces

- GIVEN a long-running agent needs to continue repository implementation after prior local slices
  have closed
- WHEN it invokes `di-effect repo autonomy execution-capsule --output json`
- THEN the payload MUST include compact coordination status, governance readiness, capability
  readiness, and extraction queue refs
- AND coordination attention MUST block autocontinuation before any implementation slice is selected
- AND the payload MUST expose one selected next action authority
- AND deeper coordination, readiness, capability-readiness, and extraction corpus details MUST
  remain available through referenced commands instead of embedded full reports

#### Scenario: execution capsule carries promotion-readiness refs

- GIVEN the global execution capsule is emitted for agent continuation
- WHEN strict promotion readiness has not been proven in the current state
- THEN the capsule MUST include a bounded `promotion_readiness` ref with status, ready flag, blocker
  count, bounded blocker ids, required actions, and artifact graph entry count
- AND the capsule summary MUST expose the promotion-readiness status without embedding full command
  output
- AND deeper proof details MUST remain behind the promotion-readiness command ref

#### Scenario: execution capsule reports latest promotion-readiness proof freshness

- GIVEN a latest promotion-readiness proof artifact exists
- WHEN the global execution capsule is emitted
- THEN the capsule MUST include a bounded latest proof ref with proof artifact path, status,
  freshness reason, stage, recorded timestamp, verdict, and evidence refs
- AND a proof MUST be fresh only when schema, stage, primary root, promotion root, workspace HEAD,
  and dirty state match the current promotion-readiness payload
- AND the capsule MUST NOT execute checks or write artifacts while reading the proof ref
