# Delta for provider-boundaries

---

## MODIFIED Requirements

### Requirement: Transition Packs Expose Provider Membranes

Transition packs MUST expose a provider membrane that distinguishes local
state/advice/proof/evidence closure from provider execution, provider persistence, mutation, and
rollback.

#### Scenario: membrane blocks unsupported provider actions

- GIVEN a current-LTS transition pack is selected
- WHEN its runtime context is projected into a plan, run, or workcell payload
- THEN the payload MUST include provider membrane fields for provider execution, provider
  persistence, mutation, rollback, proof execution, evidence write, Chronicle write, and projection
  publish support
- AND provider execution, provider persistence, mutation, and rollback MUST remain unsupported for
  current Gate A packs

#### Scenario: local filesystem observe/advise does not imply provider execution

- GIVEN a local filesystem advise transaction writes state, advice, evidence, Chronicle, and
  projection artifacts
- WHEN the provider membrane is rendered
- THEN local proof/evidence/Chronicle/projection support MAY be true for the explicit local runtime
  closure
- AND provider execution and provider persistence MUST remain false
- AND state, advice, proof, and evidence refs MUST NOT authorize mutation, rollback, block mode, or
  auto mode

#### Scenario: local filesystem apply does not imply provider execution

- GIVEN a local filesystem apply transaction writes a state snapshot and advice artifact, runs proof
  commands, and writes local evidence
- WHEN the provider membrane is rendered
- THEN state/advice/proof/evidence/Chronicle/projection support MAY be true for the local runtime
  closure
- AND provider execution and provider persistence MUST remain false
- AND state and advice refs MUST NOT authorize mutation, rollback, block mode, or auto mode
