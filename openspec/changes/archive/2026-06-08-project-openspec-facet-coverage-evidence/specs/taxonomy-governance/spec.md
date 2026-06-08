# Delta: OpenSpec Facet Coverage Evidence

---

## MODIFIED Requirements

### Requirement: Capability Profile Coverage Policy Stays In The Facet Registry

The repository OpenSpec taxonomy MUST expose capability-profile facet coverage as derived evidence
from the tracked dynamic facet registry and capability-local profiles without creating a second
facet ownership source.

#### Scenario: coverage matrix derives from existing SSOT inputs

- GIVEN capability-profile coverage is evaluated
- WHEN repository tooling builds facet coverage evidence
- THEN the evidence MUST derive matrix rows from capability-local profiles and the tracked dynamic
  facet coverage policy
- AND each row MUST expose the capability, declared axes, recommended facet values, required-axis
  coverage, authority-axis coverage, and coverage gaps
- AND the matrix MUST NOT define capability ownership, facet ownership, or dynamic facet policy
