# Delta for repo-ontology-governance

---

## MODIFIED Requirements

### Requirement: Assembly-Internal Dependency Policies Bind To Typed Module Identities

The repository MUST bind assembly-internal dependency contract rows to RepoOS `Module` IDs plus
owning `Assembly` IDs so intra-assembly structure stays typed when paths or package shapes change.

#### Scenario: Execution capsule consumes readiness through a declared projection scope

- GIVEN a strict publication proof evaluates module dependency contracts
- WHEN the autonomy execution capsule imports transition readiness facts
- THEN the transition-pack catalog and readiness projection modules MUST be owned by a declared
  typed module scope
- AND the autonomy module scope MUST declare an allowed dependency edge to that projection scope
- AND module dependency validation MUST pass without undefined same-assembly target scopes
