# Delta for taxonomy-governance

---

## MODIFIED Requirements

### Requirement: Capability Topology Changes Require Explicit Promotion Evidence

The repository MUST introduce a new live capability only when no existing live capability can own
the invariant cleanly and the proposal records the new invariant and reason explicitly.

#### Scenario: Facet-only variation does not justify a new capability

- GIVEN a maintainer evaluates work that changes lifecycle, surface, execution, consumer, or
  authority context without changing the owner object or primary invariant
- WHEN they classify the work
- THEN the work MUST stay within the existing capability plus dynamic facet context
- AND the repository MUST NOT require a new capability for facet-only variation

### Requirement: Dynamic Routing Facets Stay Orthogonal To Ownership

The repository OpenSpec taxonomy MUST keep dynamic routing context orthogonal to direct capability
ownership by requiring policy-covered machine-validated facet metadata on active change-routing
entries without changing the one live capability owner.

#### Scenario: Ownership remains single-valued when facets are present

- GIVEN a change proposal routes work to one live capability
- WHEN the proposal also includes dynamic facet metadata
- THEN the facet metadata MUST remain additive classification context
- AND the live owner MUST still resolve to exactly one capability

#### Scenario: Facet registry governs dynamic metadata

- GIVEN the repository publishes a tracked dynamic facet registry
- WHEN an active proposal includes `facet:<axis>=<value>` metadata on a capability bullet
- THEN each axis and value MUST resolve through the tracked registry
- AND archived omitted facet metadata MUST remain valid for backward compatibility

### Requirement: Active Proposal Facet Coverage Uses Registry Policy

The repository OpenSpec taxonomy MUST treat active proposal facet coverage as a projection of the
tracked dynamic facet coverage policy rather than as a separate SDD routing registry.

#### Scenario: authoring surfaces project the coverage policy

- GIVEN an authoring surface explains proposal capability bullet metadata
- WHEN it describes required dynamic facet coverage
- THEN it MUST project the tracked dynamic facet coverage policy
- AND it MUST NOT define a second proposal-specific facet registry

---

## RENAMED Requirements

### Requirement: Facet registry governs optional dynamic metadata

- FROM: Facet registry governs optional dynamic metadata
- TO: Facet registry governs dynamic metadata
