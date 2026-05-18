# Delta for provider-boundaries

---

## ADDED Requirements

### Requirement: Filesystem Governance Advice Emits Bounded Artifacts

Filesystem governance advice producers MUST write bounded local advice artifacts that remain
separate from provider execution, provider persistence, mutation, rollback, block mode, and auto
mode.

#### Scenario: filesystem advice artifact is bounded and non-mutating

- GIVEN a governance runtime is configured with the filesystem advice producer
- WHEN an observe or advise run produces advice
- THEN the advice producer MUST write a JSON artifact with a stable schema version
- AND the artifact MUST include plan, transition, subject, proof, replay command, and evidence refs
  without embedding large evidence payloads inline
- AND the returned advice ref MUST be represented as an advice ref only
- AND provider execution, provider persistence, mutation, rollback, block mode, and auto mode MUST
  remain unsupported
