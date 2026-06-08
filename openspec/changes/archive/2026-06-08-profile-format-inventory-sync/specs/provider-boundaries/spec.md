## ADDED Requirements

### Requirement: Provider Boundary Specifications Stay Formatter-Stable

Provider-boundary specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes provider-boundary spec structure

- GIVEN a live `provider-boundaries` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected provider-boundary specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `provider-boundaries` OpenSpec
  delta before local closeout
