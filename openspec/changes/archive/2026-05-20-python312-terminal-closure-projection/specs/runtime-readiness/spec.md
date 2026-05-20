# runtime-readiness Spec Delta

## ADDED Requirements

### Requirement: Python 3.12 Deferred Evidence Closure Is Explicit

Python 3.12 epoch readiness MUST distinguish cleared deferred design-prep evidence from missing
deferred design-prep evidence.

#### Scenario: empty deferred evidence is cleared

- GIVEN package runtime floors declare Python 3.12
- AND root policy declares Python 3.14 as the active maximum validated version
- AND the retired Python compatibility boundary is absent
- AND design-prep deferred entry and pack counts are both zero
- WHEN Python 3.12 epoch readiness is emitted
- THEN the `design-prep-deferred-evidence` activation gate MUST report `cleared`
- AND the readiness next action MAY remain the governed Python 3.12 epoch switch

#### Scenario: deferred evidence remains present

- GIVEN design-prep deferred entries or packs remain
- WHEN Python 3.12 epoch readiness is emitted
- THEN the `design-prep-deferred-evidence` activation gate MUST report `present`
- AND the readiness payload MUST keep deferred evidence visible without claiming current runtime
  provider, target backend, or Rust execution support
