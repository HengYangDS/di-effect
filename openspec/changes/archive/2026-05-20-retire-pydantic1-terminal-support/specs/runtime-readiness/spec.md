# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Python 3.12 Epoch Runtime Uses Pydantic 2 Validation Only

In the Python 3.12 terminal epoch, runtime readiness MUST treat Pydantic 2 as the only supported
pydantic validation surface and MUST NOT expose Pydantic 1 `parse_obj` validation helpers as current
runtime APIs.

#### Scenario: runtime-present pydantic path requires model_validate

- GIVEN a pydantic model integration is loaded through stdlib runtime-present validation helpers
- WHEN the model class exposes `model_validate`
- THEN the helper MUST validate through that callable
- AND the helper MUST use Pydantic 2 optional dependency metadata

#### Scenario: parse_obj-only models are rejected

- GIVEN a model class exposes `parse_obj` but not `model_validate`
- WHEN a current runtime pydantic helper resolves a validator
- THEN resolution MUST fail closed instead of selecting the Pydantic 1 callable
