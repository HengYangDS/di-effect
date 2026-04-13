# Delta for Taxonomy Governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Capability Registry Makes Routing Criteria Executable

The repository MUST keep an additive machine-readable capability registry that records each live capability's family, owner object, primary invariant, routing question, decision axes, explicit boundary-distinction rules, recommended facets, and historical aliases without creating a second normative owner layer.

#### Scenario: Every live capability has one registry record

- GIVEN the repository publishes live capability specs under `openspec/specs/<capability>/spec.md`
- WHEN the capability registry is loaded
- THEN each live capability MUST have exactly one registry entry
- AND the registry MUST NOT define an entry for a non-existent live capability

#### Scenario: Registry metadata stays additive to ownership

- GIVEN the capability registry records routing metadata
- WHEN maintainers inspect a live requirement
- THEN the normative owner MUST still be the containing `openspec/specs/<capability>/spec.md`
- AND the registry MUST clarify routing criteria instead of becoming a second owner layer

#### Scenario: Boundary distinctions stay explicit and reciprocal

- GIVEN a capability registry entry declares adjacent boundary distinctions
- WHEN repository validation inspects the topology
- THEN each adjacent capability MUST resolve to a live capability with a nonblank distinction rule
- AND the adjacent capability MUST declare the originating capability as a reciprocal boundary

#### Scenario: Facet-only variation does not promote a new capability

- GIVEN a maintainer evaluates work that changes lifecycle, surface, execution, consumer, or authority context without changing the owner object or primary invariant
- WHEN they classify the work
- THEN the work MUST stay within the existing capability plus optional facets
- AND the repository MUST NOT require a new capability for facet-only variation

#### Scenario: Capability split criteria remain explicit during future topology changes

- GIVEN a maintainer proposes a new or reworked capability
- WHEN they compare it against the live registry
- THEN the registry MUST make the existing owner objects, invariants, decision axes, and boundary distinctions explicit enough to justify the split or reject it
- AND the proposal MUST update the registry metadata as part of the topology change

### Requirement: Dynamic Routing Axes Stay Orthogonal To Ownership

The repository MUST keep dynamic routing context orthogonal to direct capability ownership by separating lifecycle, semantic surface, execution packaging, authority layer, and consumer instead of mixing them into overlapping axes.

#### Scenario: Docker packaging is represented as execution, not semantic surface

- GIVEN a proposal, registry entry, or published taxonomy view describes containerized OpenSpec behavior
- WHEN maintainers inspect the dynamic classification
- THEN containerized execution MUST resolve through the execution axis
- AND Docker or container packaging MUST NOT be modeled as a semantic surface

#### Scenario: Official-vs-local semantics are represented as authority

- GIVEN a change spans official OpenSpec commands and repo-local extensions
- WHEN maintainers inspect the dynamic classification
- THEN the distinction MUST be expressed through the authority axis
- AND it MUST NOT be inferred from a backend-specific wrapper root or duplicated owner tree

### Requirement: Historical Route Interpretation Stays Derived

The repository MUST interpret archived legacy routes through a tracked history-normalization policy that remains explicitly derived and separate from live ownership.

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

The repository MUST publish derived topology-health signals so maintainers can review whether the live capability set remains effective under dynamic change pressure without automating split or merge decisions.

#### Scenario: Topology health distinguishes empty, emerging, and history-normalized coverage

- GIVEN the repository generates routing-signal evidence
- WHEN maintainers inspect topology health
- THEN the report MUST distinguish live capabilities with no history, active-only history, and history-normalization-heavy coverage
- AND those signals MUST remain review inputs rather than automatic topology rewrites
