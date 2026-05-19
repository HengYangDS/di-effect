# taxonomy-governance Spec Delta

## ADDED Requirements

### Requirement: Taxonomy Coordinates Stay Derived From Live Owners

OpenSpec taxonomy projections MUST classify work through coordinate axes without creating a second
capability owner layer.

#### Scenario: taxonomy coordinate model is published

- GIVEN the live OpenSpec taxonomy overview is rendered
- WHEN it publishes topology and routing context
- THEN it MUST include the coordinate axes `subject_kind`, `rail`, `lifecycle_stage`, and
  `evidence_state`
- AND those axes MUST be described as derived classification, not canonical ownership

#### Scenario: coordinates do not override owner surfaces

- GIVEN a subject closure row carries taxonomy coordinates
- WHEN an agent resolves the normative owner
- THEN the live spec path and capability-local profile MUST remain owner truth
- AND coordinate values MUST only help route, compact, and review the transition
