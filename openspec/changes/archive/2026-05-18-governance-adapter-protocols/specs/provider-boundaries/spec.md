# Delta for provider-boundaries

---

## ADDED Requirements

### Requirement: Governance Runtime Adapters Expose Bounded Protocol Roles

The governance observe/advise runtime MUST expose distinct adapter roles for state scanning, advice
production, proof running, evidence publishing, Chronicle publishing, and projection publishing.

#### Scenario: adapter refs stay role-specific and bounded

- GIVEN a governance runtime is configured with scanner, advice, proof, evidence, Chronicle, and
  projection adapters
- WHEN an observe or advise run completes
- THEN each adapter role MUST contribute bounded refs under its own role-specific metadata key
- AND those refs MUST be merged into the evidence bundle refs without embedding large adapter
  payloads inline
- AND backend refs MUST identify only the adapter roles that actually produced refs

#### Scenario: advice is not provider execution or mutation

- GIVEN an advice producer returns advice refs for a governance run
- WHEN the outcome is projected
- THEN advice refs MUST be represented as advice refs only
- AND provider execution, provider persistence, mutation, rollback, block mode, and auto mode MUST
  remain unsupported unless a post-LTS governed change implements those gates

#### Scenario: adapter methods fail closed

- GIVEN an adapter object is present for a runtime adapter role
- WHEN it does not expose the canonical method or accepted short method for that role
- THEN the runtime MUST return a governance adapter failure
- AND the failure MUST identify the adapter stage and supported method names
