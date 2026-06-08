## ADDED Requirements

### Requirement: Repo Ontology Specifications Stay Formatter-Stable

Repo ontology governance specifications MUST remain in repository Markdown formatter output form so
full closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes repo ontology spec structure

- GIVEN a live `repo-ontology-governance` OpenSpec specification participates in full closure
  profile validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected repo ontology specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `repo-ontology-governance`
  OpenSpec delta before local closeout
