## ADDED Requirements

### Requirement: Runtime Readiness Specifications Stay Formatter-Stable

Runtime-readiness specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes runtime-readiness spec structure

- GIVEN a live `runtime-readiness` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected runtime-readiness specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `runtime-readiness` OpenSpec
  delta before local closeout
