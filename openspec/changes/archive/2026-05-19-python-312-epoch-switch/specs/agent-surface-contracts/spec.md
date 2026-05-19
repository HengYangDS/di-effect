# agent-surface-contracts Spec Delta

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: Python 3.12 epoch guidance does not preserve Python 3.12 epoch as active policy

- GIVEN the repository has completed the Python 3.12 epoch switch
- WHEN backend-neutral agent guidance describes compatibility boundaries
- THEN it MUST NOT state that `packages/di-effect-compat` or `.config/tooling/repo/py36_compat.toml`
  is the active repository-approved compatibility boundary
- AND it MUST direct future runtime compatibility work through governed epoch changes instead of
  Python 3.12 epoch wrappers
