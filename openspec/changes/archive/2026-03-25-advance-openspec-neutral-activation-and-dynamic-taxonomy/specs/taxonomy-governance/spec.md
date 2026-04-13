# Delta for Taxonomy Governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Live Capability Ownership Maps Directly To Live Spec Paths

The repository OpenSpec taxonomy MUST keep one direct normative owner per live capability by mapping each live capability to exactly one live `openspec/specs/<capability>/spec.md` file, treating former coarse grouped buckets as derived navigation only rather than live owners.

#### Scenario: Live capability owner is direct

- GIVEN a maintainer inspects a live OpenSpec requirement
- WHEN they determine its normative owner
- THEN the owner MUST be the live capability named by the containing `openspec/specs/<capability>/spec.md` path
- AND the repository MUST NOT require a second normative owner layer such as `Sub-capability`

#### Scenario: Navigation groups do not become ownership truth

- GIVEN the repository groups capabilities for human navigation or reporting
- WHEN those groups are rendered in documentation or evidence
- THEN the groups MUST remain derived navigation only
- AND they MUST NOT override or supplement direct live capability ownership

### Requirement: Dynamic Routing Facets Stay Orthogonal To Ownership

The repository OpenSpec taxonomy MUST keep dynamic routing context orthogonal to direct capability ownership by allowing optional machine-validated facet metadata on change-routing entries without changing the one live capability owner.

#### Scenario: Ownership remains single-valued when facets are present

- GIVEN a change proposal routes work to one live capability
- WHEN the proposal also includes optional dynamic facet metadata
- THEN the facet metadata MUST remain additive classification context
- AND the live owner MUST still resolve to exactly one capability

#### Scenario: Facet registry governs optional dynamic metadata

- GIVEN the repository publishes a tracked dynamic facet registry
- WHEN an active proposal includes `facet:<axis>=<value>` metadata on a capability bullet
- THEN each axis and value MUST resolve through the tracked registry
- AND omitted facet metadata MUST remain valid for backward compatibility
