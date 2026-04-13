# Delta for openspec-validation

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Capability Registry And Taxonomy Projection Stay Consistent

Repository OpenSpec validation MUST fail when capability-local profiles, live capability
specs, and generated taxonomy projections drift from one another.

#### Scenario: Live specs and capability profiles diverge

- GIVEN a live capability spec is added, removed, or renamed
- WHEN the sibling `capability.toml` file is missing, duplicated, or stale
- THEN repository validation MUST fail
- AND the failure MUST identify the missing or stale capability profile

#### Scenario: Capability owner tuples remain unique

- GIVEN capability-local profiles declare family and owner tuple metadata
- WHEN repository validation checks the live topology
- THEN each live capability MUST resolve to a unique
  `family + owner_object + primary_invariant` tuple
- AND duplicated tuples MUST fail validation

#### Scenario: Capability profile facet hints resolve through the tracked facet registry

- GIVEN a capability-local profile declares decision axes or recommended facet values
- WHEN repository validation checks that profile
- THEN each declared axis and value MUST resolve through the tracked dynamic facet
  registry
- AND unknown axes or values MUST fail validation

#### Scenario: Generated taxonomy projection matches capability-local profiles

- GIVEN the repository publishes a generated taxonomy overview block in
  `openspec/specs/README.md`
- WHEN repo-local OpenSpec validation runs
- THEN the rendered block MUST match the aggregated live capability specs and capability
  profiles exactly
- AND stale projection content MUST fail validation with a synchronization hint

### Requirement: Historical Alias Normalization Stays Explicit

Routing and reporting helpers MUST only normalize archived capability history through
aliases that are explicitly declared in capability-local profiles.

#### Scenario: Archived history uses a declared alias

- GIVEN an archived change references a historical capability alias
- WHEN routing signals normalize that entry
- THEN the alias MUST resolve through the tracked capability-local profile metadata
- AND the normalized live capability MUST be reported explicitly

#### Scenario: Undeclared alias remains unresolved

- GIVEN an archived change references a capability label that is neither live nor
  declared as an alias
- WHEN routing signals inspect that entry
- THEN the entry MUST remain unresolved
- AND the report MUST surface the unresolved label instead of silently guessing
