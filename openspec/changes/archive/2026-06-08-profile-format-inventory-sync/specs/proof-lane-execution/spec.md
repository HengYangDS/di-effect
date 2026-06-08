## ADDED Requirements

### Requirement: Proof Lane Specifications Stay Formatter-Stable

Proof-lane execution specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes proof-lane spec structure

- GIVEN a live `proof-lane-execution` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected proof-lane specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `proof-lane-execution` OpenSpec
  delta before local closeout
