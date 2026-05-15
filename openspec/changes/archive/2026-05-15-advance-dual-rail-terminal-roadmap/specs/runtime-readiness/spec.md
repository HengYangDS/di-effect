# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Mutation Preflight Is Fail-Closed

The transition runtime MUST expose mutation readiness as a fail-closed preflight payload until the
coordination, provider, rollback, and evidence gates are implemented.

#### Scenario: mutation preflight reports blockers

- GIVEN a governance or capability transition profile is selected
- WHEN mutation preflight is requested
- THEN the payload MUST report `status=blocked`, `mutation_supported=false`, and
  `mutation_executed=false`
- AND it MUST list concrete blockers for unsupported mutation, rollback, provider execution,
  provider persistence, and missing mutation-capable coordination gates

#### Scenario: apply readiness is separate from mutation readiness

- GIVEN local filesystem apply is available for proof/evidence/Chronicle/projection closure
- WHEN mutation preflight is requested for that profile
- THEN local apply support MUST NOT make mutation ready
- AND mutation readiness MUST remain blocked until a future governed change implements mutation,
  rollback, and provider persistence proof
