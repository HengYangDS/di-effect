# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Runtime Readiness Separates Current LTS From Future Runtime Activation

Runtime readiness MUST expose Python package support metadata and current verification-matrix
evidence as separate machine-readable facts. Root and package requires-python declarations MUST
state the durable Python 3.12 floor without an upper bound; tool.di_effect.python.max MUST remain
the maximum matrix version proven on 2026-07-13 rather than a package metadata cap.

#### Scenario: Python 3.12 epoch readiness reports terminal support window readiness

- GIVEN package runtime floors declare Python 3.12
- AND root policy declares Python 3.14 as the active maximum validated version
- AND root and every package requires-python declaration is >=3.12 with no upper bound
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report zero package floor blockers
- AND it MUST report zero root or package metadata-upper-bound blockers
- AND it MUST report the recorded validation maximum as Python 3.14
- AND it MUST NOT represent that validation maximum as a packaging support ceiling
- AND it MUST report zero compatibility-boundary blockers

#### Scenario: Python 3.12 epoch readiness blocks stale package upper bounds

- GIVEN root policy declares Python 3.14 as the active maximum validated version
- AND a root or package requires-python declaration contains a < or \<= upper bound
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report activation-required
- AND it MUST include a root or package metadata-upper-bound blocker with the concrete path
- AND a bound that includes Python 3.14 MUST still be treated as a blocker
