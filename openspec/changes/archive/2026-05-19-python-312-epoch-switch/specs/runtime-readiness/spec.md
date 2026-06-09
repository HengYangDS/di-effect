# runtime-readiness Spec Delta

## MODIFIED Requirements

### Requirement: Runtime Readiness Separates Current LTS From Future Runtime Activation

Runtime readiness MUST expose future runtime activation gates as machine-readable blockers before
the repository claims those runtimes as current support.

#### Scenario: Python 3.12 epoch readiness reports ready after the epoch switch

- GIVEN package runtime floors declare Python 3.12
- AND the Python 3.12 epoch package and policy boundary are absent
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report `ready-for-epoch-switch`
- AND it MUST report zero package floor blockers
- AND it MUST report zero compatibility-boundary blockers

## REMOVED Requirements

### Requirement: Python 3.12 Pre-Switch Readiness Blockers

- Reason: The Python 3.12 epoch switch makes pre-switch blocker reporting obsolete once package
  floors are raised and the runtime-floor compatibility boundary is retired.
- Migration: Use `Python 3.12 epoch readiness reports ready after the epoch switch` as the current
  readiness scenario. The removed scenario titles were
  `Python 3.12 epoch readiness reports floor blockers`,
  `Python 3.12 epoch readiness reports compatibility retirement blockers`,
  `Python 3.12 epoch readiness is read-only unless explicitly recorded`, and
  `Python 3.12 epoch readiness reads shared extraction corpus artifacts from task worktrees`.
