## ADDED Requirements

### Requirement: Python 3.12 Epoch Readiness Reports Active Terminal State

Python 3.12 epoch readiness MUST stop asking agents to run the epoch switch once root/package
activation blockers are closed and deferred design-prep evidence is empty.

#### Scenario: empty deferred evidence activates the epoch

- GIVEN package runtime floors declare Python 3.12
- AND package upper bounds include Python 3.14
- AND the retired Python compatibility boundary is absent
- AND design-prep deferred entry and pack counts are both zero
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report `active`
- AND the next action MUST direct agents toward governed post-LTS target topology work instead of
  the completed Python 3.12 epoch switch

#### Scenario: deferred evidence keeps transition routing visible

- GIVEN activation blockers are closed
- AND design-prep deferred entry or pack counts remain nonzero
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST keep reporting `ready-for-epoch-switch`
- AND it MUST keep the deferred transition candidate visible without claiming provider, target
  backend, or Rust hot-path execution support
