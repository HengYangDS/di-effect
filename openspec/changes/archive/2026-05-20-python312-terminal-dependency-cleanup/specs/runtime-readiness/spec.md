## MODIFIED Requirements

### Requirement: Runtime Readiness Separates Current LTS From Future Runtime Activation

Runtime readiness MUST expose future runtime activation gates as machine-readable blockers before
the repository claims those runtimes as current support.

#### Scenario: Python 3.12 epoch readiness reports terminal support window readiness

- GIVEN package runtime floors declare Python 3.12
- AND root policy declares Python 3.14 as the active maximum validated version
- AND every package `requires-python` upper bound includes Python 3.14
- AND the Python 3.12 epoch package and policy boundary are absent
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report `ready-for-epoch-switch`
- AND it MUST report zero package floor blockers
- AND it MUST report zero package upper-bound blockers
- AND it MUST report zero compatibility-boundary blockers

#### Scenario: Python 3.12 epoch readiness blocks stale package upper bounds

- GIVEN root policy declares Python 3.14 as the active maximum validated version
- AND a package `requires-python` upper bound excludes Python 3.14
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report `activation-required`
- AND it MUST include a `package-runtime-upper-bounds` blocker with the stale package path

## RENAMED Requirements

### Requirement: Runtime Readiness Separates Current LTS From Future Runtime Activation

- FROM: Python 3.12 epoch readiness reports ready after the epoch switch
- TO: Python 3.12 epoch readiness reports terminal support window readiness
- Reason: The terminal Python 3.12 window makes the readiness scenario include the validated maximum
  Python version and package upper-bound checks rather than only the post-switch floor state.
