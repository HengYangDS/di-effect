# Delta for provider-boundaries

---

## ADDED Requirements

### Requirement: Transition Packs Expose Provider Membranes

Transition packs MUST expose a provider membrane that distinguishes local proof/evidence closure
from provider execution, provider persistence, mutation, and rollback.

#### Scenario: membrane blocks unsupported provider actions

- GIVEN a current-LTS transition pack is selected
- WHEN its runtime context is projected into a plan, run, or workcell payload
- THEN the payload MUST include provider membrane fields for provider execution, provider
  persistence, mutation, rollback, proof execution, evidence write, Chronicle write, and projection
  publish support
- AND provider execution, provider persistence, mutation, and rollback MUST remain unsupported for
  current Gate A packs

#### Scenario: local filesystem apply does not imply provider execution

- GIVEN a local filesystem apply transaction runs proof commands and writes local evidence
- WHEN the provider membrane is rendered
- THEN proof/evidence/Chronicle/projection support MAY be true for the local runtime closure
- AND provider execution and provider persistence MUST remain false
