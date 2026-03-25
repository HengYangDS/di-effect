# Taxonomy Governance Specification

---

## Purpose

OpenSpec capability topology, routing, split and merge rules, explicit boundary distinctions, and how live ownership stays MECE.

---

## Requirements

### Requirement: Live Capability Ownership Maps Directly To Live Spec Paths

The repository OpenSpec taxonomy MUST keep one direct normative owner per live capability by mapping each live capability to exactly one live `openspec/specs/<capability>/spec.md` file and by treating any broader concern groupings as derived navigation only.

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

#### Scenario: Work spans multiple independent capability invariants

- GIVEN a proposed work item changes requirements with more than one independent live capability invariant
- WHEN those requirements are classified
- THEN the work MUST be split into separate changes or separately classified change units before implementation
- AND the proposal MUST NOT collapse the work into one ambiguous owner

### Requirement: Capability Topology Changes Require Explicit Promotion Evidence

The repository MUST introduce a new live capability only when no existing live capability can own the invariant cleanly and the proposal records the new invariant and reason explicitly.

#### Scenario: New top-level capability is introduced

- GIVEN a contributor proposes a new live capability
- WHEN the proposal is authored
- THEN the proposal MUST list that capability under `### New Capabilities`
- AND the capability bullet MUST include `primary invariant=<...>` and `reason=<...>` metadata
- AND the change MUST include `specs/<capability>/spec.md` plus `design.md`

#### Scenario: Facet-only variation does not justify a new capability

- GIVEN a maintainer evaluates work that changes lifecycle, surface, execution, consumer, or authority context without changing the owner object or primary invariant
- WHEN they classify the work
- THEN the work MUST stay within the existing capability plus optional facets
- AND the repository MUST NOT require a new capability for facet-only variation

### Requirement: Capability Boundary Distinctions Stay Explicit

The repository OpenSpec taxonomy MUST keep boundary distinctions explicit enough that neighboring capabilities stay separable under dynamic scenarios.

#### Scenario: Registry boundary distinctions remain explicit and reciprocal

- GIVEN the repository publishes tracked capability boundary distinctions
- WHEN a maintainer inspects adjacent capability boundaries
- THEN each adjacent boundary MUST resolve to a live capability with a nonblank distinction rule
- AND the adjacent capability MUST declare the originating capability as a reciprocal boundary

#### Scenario: Boundary distinctions do not replace ownership

- GIVEN the capability registry records boundary distinctions
- WHEN maintainers inspect a live requirement
- THEN the containing `openspec/specs/<capability>/spec.md` path MUST remain the normative owner
- AND the boundary distinctions MUST clarify routing criteria instead of becoming a second owner layer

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

### Requirement: Historical Route Interpretation Stays Derived

The repository OpenSpec taxonomy MUST interpret archived legacy routes through a tracked history-normalization policy that remains explicitly derived and separate from live ownership.

#### Scenario: Archived history uses one tracked normalization contract

- GIVEN an archived proposal contains a legacy capability label, legacy `via=` token, or legacy facet axis or value
- WHEN repository routing evidence interprets that history
- THEN the interpretation MUST resolve through the tracked history-normalization policy
- AND the repository MUST NOT rewrite archived proposal text to current live capability labels

#### Scenario: Ambiguous or demo-only legacy history stays explicit

- GIVEN archived route history cannot map cleanly to one live capability or is classified as demo-only evidence
- WHEN maintainers review routing history
- THEN the report MUST classify the entry explicitly as ambiguous or out-of-taxonomy
- AND the repository MUST NOT force a false live owner just to improve coverage counts

### Requirement: Taxonomy Health Uses Derived Review Signals

The repository OpenSpec taxonomy MUST publish derived topology-health signals so maintainers can review whether the live capability set remains effective under dynamic change pressure without automating split or merge decisions.

#### Scenario: Topology health distinguishes empty, emerging, and history-normalized coverage

- GIVEN the repository generates routing-signal evidence
- WHEN maintainers inspect topology health
- THEN the report MUST distinguish live capabilities with no history, active-only history, and history-normalization-heavy coverage
- AND those signals MUST remain review inputs rather than automatic topology rewrites
