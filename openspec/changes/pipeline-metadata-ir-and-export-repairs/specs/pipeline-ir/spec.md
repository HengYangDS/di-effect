## MODIFIED Requirements

### Requirement: Mandatory Audit Envelope

Every IR emission MUST return an audit envelope that holds `pipeline.ir.hash`, the CAS hash of the
stored pipeline IR, `policy.profile` and `policy.registry.version`; `query.ir.logical.hash` when a
logical query IR is stored; and `release.version` and `run_id` when the pipeline carries them. A
caller MUST NOT be able to add or replace a key.

#### Scenario: Audit Trail Generation

- **GIVEN** a pipeline spec
- **WHEN** its IR is emitted twice
- **THEN** both envelopes MUST hold the same `pipeline.ir.hash`
- **AND** it MUST equal the CAS hash under which the pipeline IR payload is stored

#### Scenario: the envelope holds only the keys that the emitter writes

- **GIVEN** a pipeline spec with no SQL step, no `release.version` and no run context
- **WHEN** its IR is emitted
- **THEN** the envelope MUST hold `pipeline.ir.hash`, `policy.profile` and `policy.registry.version`
  and no other key
