# taxonomy-governance Spec Delta

## ADDED Requirements

### Requirement: Capability Taxonomy Avoids Placeholder Current Truth

Live taxonomy projections MUST avoid stale placeholder purpose text and weak routing boundaries.

#### Scenario: live capability purpose is current truth

- GIVEN a live capability appears in `openspec/specs/README.md`
- WHEN its purpose is rendered from `openspec/specs/<capability>/spec.md`
- THEN the purpose MUST describe current behavior rather than a historical archive placeholder
- AND placeholder text such as `TBD` MUST be treated as taxonomy debt

#### Scenario: routing metadata clarifies owner boundaries

- GIVEN a capability profile publishes a routing question
- WHEN an agent chooses an OpenSpec owner for a change
- THEN the routing question and primary invariant SHOULD distinguish the owner from neighboring
  capabilities in the same family
- AND facet metadata MUST remain dynamic context rather than a second owner layer

#### Scenario: support and backend boundary facets stay dynamic

- GIVEN a live capability must distinguish current LTS support from target design or deferred
  post-LTS material
- OR it must distinguish repo-owned semantic artifacts from adapter projections and external runtime
  ownership
- WHEN capability-local metadata publishes these distinctions
- THEN the metadata MUST use tracked dynamic facet axes rather than creating a second capability
  owner layer
