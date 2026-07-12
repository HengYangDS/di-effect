# agent-surface-contracts Spec Delta

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing command surfaces MUST emit compact, machine-readable continuation payloads rather than
long historical prompts. These payloads MUST keep detailed proof, extraction corpus, coordination,
and runtime evidence behind stable command or artifact refs, MUST distinguish fresh evidence from
stale local state, and MUST expose bounded iteration preflight posture before agents attempt
closeout or publication.

#### Scenario: execution capsule summarizes agentic iteration preflight

- GIVEN the global execution capsule is emitted for agent continuation
- WHEN the latest promotion-readiness proof is fresh, passed, and matches the current stage, primary
  root, promotion root, workspace HEAD, and dirty state
- AND the fail-closed promotion-readiness payload has no blocker other than
  `strict-readiness-checks-not-run`
- THEN the capsule MUST include a bounded `iteration_preflight` ref that reports strict-push
  readiness from the fresh proof
- AND the ref MUST expose host environment readiness, bounded non-blocking auxiliary environment
  issues, unresolved blocker ids, and the next action
- AND the capsule MUST NOT execute proof commands, mutate branches, mutate OpenSpec state, or write
  artifacts while producing the ref

#### Scenario: stale or blocked preflight remains blocked

- GIVEN the global execution capsule is emitted for agent continuation
- WHEN the latest promotion-readiness proof is stale, missing, failed, invalid, or does not match
  the current promotion-readiness payload
- OR the current fail-closed payload reports blockers beyond `strict-readiness-checks-not-run`
- THEN the `iteration_preflight` ref MUST remain blocked
- AND the next action MUST point to the bounded remediation or proof command rather than treating
  old evidence as current readiness
