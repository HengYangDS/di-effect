# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Dependency And Tooling Versions Track Supported Latest Stable

Runtime readiness surfaces MUST keep Python 3.12+ dependency declarations, development tooling, CI
bootstrap tools, and Docker Compose runtime image tags aligned with the latest stable versions that
are compatible with repository policy and upstream resolver or registry constraints.

#### Scenario: latest stable dependency surfaces are generated consistently

- GIVEN maintainers update Python dependency and tooling declarations for Python 3.12+
- WHEN generated requirements, package requirements, and lockfiles are refreshed
- THEN the generated files MUST match their tracked SSOT inputs
- AND latest stable candidates that cannot resolve MUST be documented as explicit compatibility
  exceptions with resolver evidence

#### Scenario: runtime image upgrades preserve pullable compose stacks

- GIVEN maintainers update Docker Compose runtime image tags
- WHEN the compose configurations are rendered with the tracked tools env example
- THEN every tracked compose file MUST remain parseable
- AND image tags that are not upgraded MUST have a compatibility or manifest-availability reason

#### Scenario: CI bootstrap tools stay on current stable releases

- GIVEN hosted CI or Dockerfile bootstrap logic pins external tool versions
- WHEN those pins are updated
- THEN the corresponding hosted template or generated CI surface MUST remain synchronized
- AND the pinned release artifacts MUST be available from the upstream registry or release source
