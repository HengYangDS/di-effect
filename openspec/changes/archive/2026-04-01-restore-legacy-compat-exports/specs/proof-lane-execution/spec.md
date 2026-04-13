# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Compatibility Proofs Preserve Optional-Backend Failure Signals

Compatibility proofs MUST keep optional-backend import failures and legacy export checks observable
on supported runtime surfaces.

#### Scenario: explicit backend selection raises deterministic import failures

- GIVEN compat validation requests the `immutables` or `pyrsistent` map backend explicitly
- WHEN the backend dependency is unavailable
- THEN the compat helper MUST raise `ImportError` from the backend load path
- AND the failure MUST remain interceptable through the standard import hook path used by the
  proof

#### Scenario: legacy export checks remain importable on wrapper surfaces

- GIVEN proof lanes or tests import compatibility names from runtime wrapper modules
- WHEN the underlying helpers move to narrower modules
- THEN those legacy names MUST remain importable from the wrapper surfaces
- AND validation MUST not need to retarget deeper private modules just to observe the supported
  contract
