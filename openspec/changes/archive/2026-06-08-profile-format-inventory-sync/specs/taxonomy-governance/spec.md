## ADDED Requirements

### Requirement: Taxonomy Governance Specifications Stay Formatter-Stable

Taxonomy-governance specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes taxonomy-governance spec structure

- GIVEN a live `taxonomy-governance` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected taxonomy-governance specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `taxonomy-governance` OpenSpec
  delta before local closeout
