## MODIFIED Requirements

### Requirement: Dependency Floors Match The Terminal Python Epoch

Repository dependency proof lanes MUST reject direct dependency floors that preserve the
pre-terminal Python epoch after the canonical lock evidence has moved forward. Dependency floor,
manifest, and lock refreshes MUST use the existing package metadata and requirements workflows as
the only dependency authority.

#### Scenario: direct dependency floors stay aligned with current lock evidence

- GIVEN the canonical dev lock proves a direct runtime dependency at a newer version
- WHEN package dependency consistency and floor checks run
- THEN active package metadata MUST NOT keep stale lower floors for that dependency
- AND generated requirements MUST mirror the updated package metadata

#### Scenario: upgraded locks stay generated from the requirements SSOT

- GIVEN maintainers refresh dependency versions for the active Python support window
- WHEN generated requirements and lockfiles change
- THEN `.txt` manifests MUST be regenerated from package metadata and
  `tool.di_effect.dev_requirements`
- AND `.lock` files MUST be regenerated through the tracked
  `uv pip compile --universal --no-strip-markers` workflow
- AND no root `uv.lock` or alternate package-management authority may be introduced
