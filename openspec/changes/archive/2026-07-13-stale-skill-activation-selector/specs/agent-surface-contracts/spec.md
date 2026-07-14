# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Activation Selectors Match Live Tracked Surfaces

The repository skill-activation contract MUST NOT retain a path selector for a removed tracked
surface. A path that names a removed selector MUST remain unmatched unless a current tracked surface
explicitly reintroduces it under a separately validated contract update.

#### Scenario: deleted Node version selector remains unmatched

- GIVEN the root `.node-version` selector is absent from the tracked repository
- WHEN activation is resolved for `.node-version`
- THEN no active skill MUST be selected for that removed path
- AND the activation payload MUST report `.node-version` as unmatched
