## ADDED Requirements

### Requirement: Python 3.12 Capsule Projection Is Type-Checkable

Python 3.12 execution-capsule refs MUST remain bounded mapping projections that pass the repository
static type gates.

#### Scenario: mapping normalization is explicit

- GIVEN the execution capsule projects a Python 3.12 readiness payload
- WHEN nested payload values are normalized into bounded mapping refs
- THEN the projection helper MUST expose type-checkable `Mapping[str, object]` values
- AND strict publication type gates MUST NOT need to infer unchecked mapping key/value types
