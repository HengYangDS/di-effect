# kernel Delta

## ADDED Requirements

### Requirement: Transition Runs Use Controlled Effect Levels

The shared transition runtime MUST expose effect levels as an explicit pack contract and MUST fail
closed before proof, provider, evidence, Chronicle, projection, or mutation side effects when the
selected pack does not support the requested effect level.

#### Scenario: apply is blocked without an execution closure

- GIVEN a transition profile resolves to a current governance or capability pack
- AND the pack declares only `dry-run` and `advise` effect levels
- WHEN `di-effect repo transition run --profile profile.json --effect-level apply` is evaluated
- THEN the controlled run MUST return a blocked transaction envelope
- AND it MUST report that `apply` is unsupported for the selected pack
- AND it MUST NOT execute proofs, providers, evidence writes, Chronicle writes, projections, or
  mutations

#### Scenario: dry-run and advise stay side-effect-free

- GIVEN a transition profile resolves to a current governance or capability pack
- WHEN the profile is run with `dry-run` or `advise` effect level
- THEN the run MUST emit a succeeded controlled transaction envelope
- AND it MUST keep all runtime side-effect flags false
