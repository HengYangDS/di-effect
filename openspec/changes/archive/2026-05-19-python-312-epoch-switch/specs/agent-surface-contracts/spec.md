# agent-surface-contracts Spec Delta

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: Python 3.12 epoch guidance does not preserve Python 3.12 epoch as active policy

- GIVEN the repository has completed the Python 3.12 epoch switch
- WHEN backend-neutral agent guidance describes compatibility boundaries
- THEN it MUST NOT state that `packages/removed wrapper package` or
  `.config/tooling/repo/runtime-floor-policy.toml` is the active repository-approved compatibility
  boundary
- AND it MUST direct future runtime compatibility work through governed epoch changes instead of
  Python 3.12 epoch wrappers

## REMOVED Requirements

### Requirement: Pre-Epoch Backend Wrapper Activation Scenarios

- Reason: The Python 3.12 epoch switch replaces the inactive runtime-floor wrapper-boundary framing
  with a backend-neutral agent contract that does not preserve Python 3.12 epoch wrappers as active
  policy.
- Migration: Retain the `Backend-Neutral Root Activation` requirement and the
  `Python 3.12 epoch guidance does not preserve Python 3.12 epoch as active policy` scenario as the
  current behavior. The removed scenario titles were
  `Root activation points to canonical tracked surfaces` and `Backend wrappers stay optional`.
