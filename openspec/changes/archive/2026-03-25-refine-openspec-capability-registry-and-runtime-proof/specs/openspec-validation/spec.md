# Delta for Openspec Validation

______________________________________________________________________

## ADDED Requirements

### Requirement: Capability Registry And Taxonomy Projection Stay Consistent

Repository OpenSpec validation MUST fail when the tracked capability registry, live capability specs, and generated taxonomy projections drift from one another.

#### Scenario: Registry and live specs diverge

- GIVEN a live capability spec is added, removed, or renamed
- WHEN the capability registry or generated overview is not updated to match
- THEN repository validation MUST fail
- AND the failure MUST identify the missing or stale registry or projection entry

#### Scenario: Registry decision axes and recommended facets resolve through the tracked facet registry

- GIVEN a capability registry entry declares decision axes or recommended facet values
- WHEN repository validation checks that entry
- THEN each declared axis and value MUST resolve through the tracked dynamic facet registry
- AND unknown axes or values MUST fail validation

#### Scenario: Boundary distinctions remain valid and reciprocal

- GIVEN a capability registry entry declares boundary distinctions
- WHEN repository validation checks that entry
- THEN each boundary reference MUST resolve to a live capability distinct from the current capability
- AND each distinction MUST be nonblank
- AND the neighboring capability MUST declare the originating capability as a reciprocal boundary

### Requirement: Historical Alias Normalization Stays Explicit

Routing and reporting helpers MUST only normalize archived capability history through aliases that are explicitly declared in the tracked capability registry.

#### Scenario: Archived history uses a declared alias

- GIVEN an archived change references a historical capability alias
- WHEN routing signals normalize that entry
- THEN the alias MUST resolve through the tracked capability registry
- AND the normalized live capability MUST be reported explicitly

#### Scenario: Undeclared alias remains unresolved

- GIVEN an archived change references a capability label that is neither live nor declared as an alias
- WHEN routing signals inspect that entry
- THEN the entry MUST remain unresolved
- AND the report MUST surface the unresolved label instead of silently guessing

### Requirement: Dynamic Facet Policy Preserves Orthogonal Axes

Repository OpenSpec validation MUST reject tracked dynamic facet policy that mixes semantic surfaces with execution or authority semantics.

#### Scenario: Surface axis rejects container packaging tokens

- GIVEN the tracked dynamic facet registry is validated
- WHEN the `surface` axis includes tokens such as `docker`, `container`, `host`, or other execution concepts
- THEN repository validation MUST fail
- AND the failure MUST direct maintainers to represent execution through a dedicated execution axis

#### Scenario: Execution axis rejects semantic surface tokens

- GIVEN the execution axis includes semantic surface tokens such as `cli`, `mcp`, `skills`, `docs`, or `schema`
- WHEN repository validation checks the tracked dynamic facet registry
- THEN repository validation MUST fail
- AND the failure MUST direct maintainers to represent semantic surface through the surface axis

### Requirement: Historical Route Normalization Policy Stays Explicit

Routing and reporting helpers MUST interpret archived legacy capability and facet metadata only through the tracked history-normalization policy.

#### Scenario: Tracked historical normalization can map archived capability routes

- GIVEN an archived proposal uses a legacy capability label or legacy `via=` token that has a tracked one-to-one normalization rule
- WHEN routing signals evaluate that history
- THEN the report MUST normalize the archived entry to the declared live capability
- AND the report MUST preserve that the entry was historically normalized rather than directly authored against the live capability

#### Scenario: Historical normalization can classify ambiguous or demo-only routes

- GIVEN archived history uses a legacy umbrella bucket or demo-only capability name
- WHEN the tracked policy evaluates that history
- THEN the report MUST classify the entry explicitly as ambiguous-historical or out-of-taxonomy
- AND the report MUST NOT guess a direct live owner

### Requirement: Historical Facet Drift Stays Visible

Repository OpenSpec routing evidence MUST normalize known archived facet drift explicitly and exclude invalid archived facet metadata from valid facet coverage.

#### Scenario: Known archived facet drift normalizes through tracked rules

- GIVEN an archived proposal uses a legacy facet axis or value such as execution encoded as surface or mode
- WHEN routing-signal evidence evaluates the archived metadata
- THEN the repository MUST normalize that archived metadata only through the tracked history-normalization policy
- AND valid normalized facet values MAY contribute to current facet coverage

#### Scenario: Untranslatable archived facet metadata stays visible

- GIVEN archived facet metadata cannot be translated into the current tracked facet registry
- WHEN routing-signal evidence evaluates that entry
- THEN the invalid facet metadata MUST be reported separately
- AND the invalid values MUST NOT be counted as valid live facet coverage
