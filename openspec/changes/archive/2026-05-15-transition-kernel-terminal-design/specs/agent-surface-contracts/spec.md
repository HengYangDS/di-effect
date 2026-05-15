# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Agentic Work Uses Transition Coordination Objects

Agentic programming surfaces MUST express work through transition coordination objects rather than
through hidden provider memory, long prompt transcripts, or chat-local state.

#### Scenario: agent task can be resumed without chat history

- GIVEN an agent receives a task in a governed collaboration session
- WHEN the agent pauses, hands off, or is replaced
- THEN the next actor MUST be able to resume from machine-readable intent, subject, role, proof,
  handoff, and evidence references
- AND provider chat history MUST NOT be the only source of safe-action context

#### Scenario: agent role authority stays bounded

- GIVEN one model performs more than one role on a small transition
- WHEN the transition is reviewed
- THEN build output, verification evidence, review recommendation, and Chronicle fact MUST remain
  separate objects
- AND narration from one role MUST NOT silently satisfy another role's proof obligation

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional
to the current subject and proof closure.

#### Scenario: next action card is compact

- GIVEN a claimable or resumable agent task exists
- WHEN the default context capsule is generated
- THEN it MUST include a compact next action card with goal, allowed paths, proof command, and
  current blocker
- AND large logs, full board text, complete chat transcripts, and broad docs corpora MUST be
  referenced by artifact path or trace id instead of embedded by default

#### Scenario: deeper context is loaded by reference

- GIVEN the agent needs deeper context than the default capsule
- WHEN it requests L1 or L2 context
- THEN the capsule MUST expose subject cards, proof seeds, handoff packets, evidence bundles, file
  slices, or trace refs on demand
- AND loading deeper context MUST NOT mutate coordination state by itself

### Requirement: Human Gates Are Explicit And Sparse

Agentic surfaces MUST ask humans only at judgment, authority, destructive, security, public API,
budget, or incompatible-owner boundaries.

#### Scenario: nonblocking ambiguity becomes an assumption

- GIVEN an agent encounters a minor naming, layout, or tactic ambiguity
- WHEN the ambiguity does not change safe execution or user-facing acceptance
- THEN the agent SHOULD choose the local pattern and record an assumption
- AND it MUST NOT repeatedly ask the human for nonblocking preference details

#### Scenario: destructive or authority ambiguity asks before mutation

- GIVEN an agent plans destructive action, security-sensitive change, public API break, or
  incompatible subject ownership
- WHEN the ambiguity cannot be made safe by observe or dry-run behavior
- THEN the agent MUST ask for a human decision before mutation
- AND the decision MUST be recorded in the transition evidence or handoff packet
