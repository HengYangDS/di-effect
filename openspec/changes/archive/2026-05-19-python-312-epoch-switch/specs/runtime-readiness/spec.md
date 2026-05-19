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
