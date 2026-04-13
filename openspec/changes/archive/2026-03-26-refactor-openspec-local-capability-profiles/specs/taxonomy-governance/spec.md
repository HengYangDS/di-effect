# Delta for taxonomy-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Capability Profiles Stay Co-Located With Live Owners

Repository OpenSpec taxonomy metadata MUST live beside each live capability owner through
one `openspec/specs/<capability>/capability.toml` file rather than through a separate
central capability registry.

#### Scenario: Live capability publishes one local profile

- GIVEN a live capability exists at `openspec/specs/<capability>/spec.md`
- WHEN maintainers inspect the tracked topology metadata for that capability
- THEN the repository MUST provide exactly one sibling `capability.toml` file
- AND that file MUST remain support metadata rather than a second normative owner

#### Scenario: Central registry is not canonical truth

- GIVEN repository tooling needs family, owner tuple, routing question, aliases, or
  facet hints for a live capability
- WHEN it resolves capability topology metadata
- THEN it MUST aggregate the metadata from capability-local profiles
- AND a central registry file MUST NOT be required as the canonical source of that data

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Live Capability Ownership Maps Directly To Live Spec Paths

The repository OpenSpec taxonomy MUST keep one direct normative owner per live capability
by mapping each live capability to exactly one live `openspec/specs/<capability>/spec.md`
file and by treating any broader concern groupings or support profiles as derived routing
or navigation aids only.

#### Scenario: Live capability owner is direct

- GIVEN a maintainer inspects a live OpenSpec requirement
- WHEN they determine its normative owner
- THEN the owner MUST be the live capability named by the containing
  `openspec/specs/<capability>/spec.md` path
- AND the repository MUST NOT require a second normative owner layer such as
  `Sub-capability`

#### Scenario: Navigation groups and profiles do not become ownership truth

- GIVEN the repository groups capabilities for navigation or publishes local capability
  profiles
- WHEN those groups or profiles are rendered in documentation or evidence
- THEN they MUST remain derived routing or navigation aids only
- AND they MUST NOT override or supplement direct live capability ownership

#### Scenario: Work spans multiple independent capability invariants

- GIVEN a proposed work item changes requirements with more than one independent live
  capability invariant
- WHEN those requirements are classified
- THEN the work MUST be split into separate changes or separately classified change units
  before implementation
- AND the proposal MUST NOT collapse the work into one ambiguous owner

### Requirement: Capability Boundary Distinctions Stay Explicit

The repository OpenSpec taxonomy MUST keep neighboring capabilities separable through
capability-local owner tuples and routing questions instead of an exhaustive reciprocal
boundary matrix.

#### Scenario: Owner tuple stays unique

- GIVEN the repository publishes capability-local profiles
- WHEN maintainers inspect the live topology
- THEN each live capability MUST declare a nonblank `family`, `owner_object`, and
  `primary_invariant`
- AND the resulting owner tuple MUST remain unique across the live capability set

#### Scenario: Routing guidance stays capability-local and lightweight

- GIVEN a capability-local profile publishes routing guidance
- WHEN maintainers inspect neighboring capabilities under dynamic scenarios
- THEN the profile MUST provide a routing question that helps confirm the owner
- AND the repository MUST NOT require every neighboring capability pair to publish
  reciprocal distinction rules

#### Scenario: Boundary guidance does not replace ownership

- GIVEN the repository aggregates capability-local routing guidance
- WHEN maintainers inspect a live requirement
- THEN the containing `openspec/specs/<capability>/spec.md` path MUST remain the
  normative owner
- AND the aggregated guidance MUST clarify routing criteria instead of becoming a second
  owner layer
