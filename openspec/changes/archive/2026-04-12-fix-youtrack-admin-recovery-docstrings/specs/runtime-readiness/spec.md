# Delta for runtime-readiness

______________________________________________________________________

## ADDED Requirements

### Requirement: Local YouTrack Admin-Recovery Helpers Stay Docstring-Compliant

Policy-governed helper functions that implement local YouTrack admin-recovery verification or Hub API access MUST keep their docstrings aligned with the live function signature contract so runtime-recovery maintenance does not fail policy closure on documentation drift alone.

#### Scenario: admin-recovery helper docstrings drift from the lint contract

- GIVEN a change touches local YouTrack admin-recovery helpers under
  `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/`
- WHEN pydoclint validates the touched recovery verification and Hub API modules
- THEN helper docstrings in those modules MUST satisfy the active repository
  docstring rules
- AND policy closure MUST fail until the helper documentation matches the live
  argument and return contract

#### Scenario: docstring-only recovery maintenance preserves runtime behavior

- GIVEN a change updates only helper docstrings in the local YouTrack
  admin-recovery verification and Hub API modules
- WHEN targeted pydoclint and full policy run after the update
- THEN the touched modules MUST pass the docstring gate
- AND the change MUST not require runtime behavior changes to the recovery flow
