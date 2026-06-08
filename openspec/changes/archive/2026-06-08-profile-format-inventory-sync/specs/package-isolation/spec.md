## ADDED Requirements

### Requirement: Package Isolation Specifications Stay Formatter-Stable

Package-isolation specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes package-isolation spec structure

- GIVEN a live `package-isolation` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected package-isolation specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `package-isolation` OpenSpec
  delta before local closeout
