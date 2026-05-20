## ADDED Requirements

### Requirement: Dependency Floors Match The Terminal Python Epoch

Repository dependency proof lanes MUST reject direct dependency floors that preserve the
pre-terminal Python epoch after the canonical lock evidence has moved forward.

#### Scenario: direct dependency floors stay aligned with current lock evidence

- GIVEN the canonical dev lock proves a direct runtime dependency at a newer version
- WHEN package dependency consistency and floor checks run
- THEN active package metadata MUST NOT keep stale lower floors for that dependency
- AND generated requirements MUST mirror the updated package metadata
