# Delta for Runtime Readiness

---

## ADDED Requirements

### Requirement: Dependency Tooling Refresh Preserves Python 3.12+ Readiness

Repository runtime readiness MUST keep dependency, lock, hook, npm, CI, pixi, and container version
surfaces on latest stable Python 3.12+ compatible releases or document a concrete resolver
exception.

#### Scenario: latest stable refresh uses repository authorities

- GIVEN maintainers refresh dependency and tooling versions for the repository
- WHEN a version surface is generated from repository dependency authorities
- THEN maintainers MUST update the authority first
- AND regenerate the generated requirement or lock projection through the repository command plane
- AND generated projections MUST NOT become independent dependency authorities

#### Scenario: resolver exceptions remain explicit

- GIVEN a direct or transitive upstream dependency prevents latest stable adoption under
  Python 3.12+
- WHEN maintainers keep an upper bound, pinned version, or older stable release
- THEN the retained constraint MUST be backed by resolver evidence
- AND the constraint MUST remain scoped to the affected compatibility lane

#### Scenario: maintainer route verifies remote CI

- GIVEN the local upgrade task has passed local closeout
- WHEN maintainers publish the completed refresh
- THEN they MUST push `dev` and `master` through the maintainer route
- AND verify remote CI passes for the final pushed SHA on both refs
