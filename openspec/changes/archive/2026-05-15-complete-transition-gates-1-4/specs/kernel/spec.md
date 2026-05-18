# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Gate A Profiles Are Statically Explainable

The kernel command plane MUST provide a static explanation surface for Gate A transition profiles so
users and agents can inspect profile-to-pack selection, proof and evidence declarations, and
unsupported runtime actions before executing observe or advise runtime commands.

#### Scenario: profiles can be checked with next actions

- GIVEN an external governance profile or shared `TransitionProfile` JSON file exists
- WHEN `di-effect repo transition profile-check --profile <profile.json>` is invoked
- THEN the command MUST load and statically explain the profile through the same pack selection path
- AND it MUST report status, diagnostics, selected pack, and next actions without executing or
  writing anything

#### Scenario: shared profile pack identity is first class

- GIVEN a shared `TransitionProfile` mapping declares `pack_id`
- WHEN the profile is coerced, explained, checked, planned, or run
- THEN the first-class `pack_id` MUST drive current pack selection unless an explicit CLI `--pack`
  override is supplied

#### Scenario: provider-neutral transition plans can be built from profiles

- GIVEN a statically ready external governance or shared transition profile
- WHEN `di-effect repo transition plan --profile <profile.json>` is invoked
- THEN the command MUST emit a provider-neutral transition plan payload with profile id, pack id,
  rail, mode, subjects, contracts, proofs, evidence sinks, runtime posture, and diagnostics
- AND it MUST NOT execute proofs, providers, filesystem adapters, or mutations

#### Scenario: controlled transition runs remain side-effect constrained

- GIVEN a statically ready external governance or shared transition profile
- WHEN `di-effect repo transition run --profile <profile.json> --mode observe` or `--mode advise` is
  invoked
- THEN the command MUST emit a run and outcome payload backed by the provider-neutral transition
  contracts
- AND the payload MUST state that proof execution, provider execution, provider persistence,
  Chronicle writing, projection publication, and mutation did not execute
- AND unsupported block, auto, mutation, rollback, provider execution, and provider persistence
  modes MUST be rejected or reported before execution
