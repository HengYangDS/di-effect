# Delta: Agent Surface Scenario Topology Titles

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Evidence Tracks Remote CI Residuals

Agent surface specs MUST keep scenario headings unique within the live capability so topology
diagnostics can identify coverage anchors without ambiguity.

#### Scenario: remote CI residual capture records GitLab dependency evidence

- FROM Scenario: GitLab job trace capture records dependency residual evidence
- TO Scenario: remote CI residual capture records GitLab dependency evidence
- GIVEN the live agent-surface-contracts spec contains a GitLab dependency residual capture scenario
  under remote CI residual routing
- WHEN live spec topology validation runs
- THEN this scenario MUST use a title distinct from hook timing context scenarios

### Requirement: Skill Opportunity Evidence Preserves Hook Timing Policy Context

Agent surface specs MUST keep scenario headings unique within the live capability so topology
diagnostics can identify coverage anchors without ambiguity.

#### Scenario: GitLab dependency trace capture stays separate from hook timing context

- FROM Scenario: GitLab job trace capture records dependency residual evidence
- TO Scenario: GitLab dependency trace capture stays separate from hook timing context
- GIVEN the live agent-surface-contracts spec contains GitLab dependency residual evidence near hook
  timing context diagnostics
- WHEN live spec topology validation runs
- THEN this scenario MUST use a title distinct from remote CI residual routing scenarios
