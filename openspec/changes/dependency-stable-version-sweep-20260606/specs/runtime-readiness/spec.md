# runtime-readiness Delta

## MODIFIED Requirements

### Requirement: Dependency And Tooling Versions Track Supported Latest Stable

Runtime readiness surfaces MUST keep Python 3.12+ dependency declarations, development tooling, CI
bootstrap tools, optional catalog facts, npm-managed tool locks, and Docker Compose runtime image
tags aligned with supported stable versions that remain compatible with repository policy and
upstream resolver or registry constraints.

#### Scenario: stable-version sweep refreshes generated dependency and tooling mirrors

- GIVEN maintainers perform a repository-wide stable-version dependency and tooling sweep for the
  Python 3.12+ support window
- WHEN direct dependency metadata, generated requirements, optional catalog facts, npm lock data,
  and local runtime image tags are refreshed
- THEN generated requirements and lock files MUST resolve under the active Python 3.12+ support
  window
- AND dev tool pins, pre-commit-managed hooks, npm tool locks, and Docker Compose image tags MUST
  either advance to the current stable compatible version or keep an explicit compatibility
  rationale
- AND mirrored provider package facts MUST match the direct requirement version recorded by the
  owning package metadata
