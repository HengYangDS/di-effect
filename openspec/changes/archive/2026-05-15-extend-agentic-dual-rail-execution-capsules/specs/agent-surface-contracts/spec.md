# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agentic Work Uses Transition Coordination Objects

Agentic programming surfaces MUST express work through transition coordination objects rather than
through hidden provider memory, long prompt transcripts, or chat-local state.

#### Scenario: long-run checkpoint emits bounded continuation views

- GIVEN a long-run checkpoint exists or is being materialized
- WHEN an agent requests status, next-action, or capsule output
- THEN the emitted payload MUST remain bounded and machine-readable
- AND it MUST expose goal, role, active phase, next action, evidence refs, workcell refs, blockers,
  proof or validation commands, and closeout commands without embedding full transcripts or logs

#### Scenario: evidence gate is visible before continuation

- GIVEN a long-running phase declares required evidence refs or blockers
- WHEN the long-run capsule is emitted
- THEN the capsule MUST report whether the evidence gate is satisfied
- AND blocked or missing-evidence continuation MUST be visible to the next actor before automatic
  continuation is attempted

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: long-run capsule can be loaded without deep context

- GIVEN a resuming agent continues a long-running repository task
- WHEN it loads the long-run capsule
- THEN it MUST get the current role, owner surface, allowed paths, next action, proof commands,
  validation commands, blockers, assumptions, and artifact references
- AND deeper context MUST remain referenced by path rather than embedded by default
