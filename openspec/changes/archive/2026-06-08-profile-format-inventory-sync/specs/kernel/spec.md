## ADDED Requirements

### Requirement: Kernel Specifications Stay Formatter-Stable

Kernel specifications MUST remain in repository Markdown formatter output form so full closure
profile runs do not leave repeated live-spec formatting drift in task or coordination worktrees.

#### Scenario: full closure profile normalizes kernel spec structure

- GIVEN a live `kernel` OpenSpec specification participates in full closure profile validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected kernel specification MUST be normalized with `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `kernel` OpenSpec delta before
  local closeout
