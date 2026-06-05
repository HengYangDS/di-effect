# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Development Requirement Fixtures Track Locked Tooling Projections

Runtime readiness proof fixtures MUST compare Python 3.12+ development tooling declarations against
the current generated requirements and lock projections, including Python version markers that
exclude unsupported Python versions.

#### Scenario: docformatter fixture follows generated Python 3.14 boundary

- GIVEN maintainers refresh development tooling requirements and lock projections
- AND a tool such as `docformatter` is constrained away from Python 3.14 by the generated surfaces
- WHEN repository tests assert the generated dev requirements and lock projections
- THEN the expected package version MUST match the generated projection
- AND the expected Python marker MUST preserve the tracked exclusion boundary
- AND removed transitive dependencies MUST NOT be required only to preserve historical lock contents
