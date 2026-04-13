# Delta for Governance

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Capability Taxonomy Governance

The repository OpenSpec taxonomy MUST remain MECE under dynamic change load by routing
each live requirement to exactly one primary sub-capability and exactly one parent
current-truth capability, publishing the live sub-capability registry in each capability
boundary doc, deriving any published taxonomy overview and routing-signal evidence from
those live boundary docs plus tracked change metadata, validating proposal `via=` labels
against that live registry, and using explicit split or merge scorecards before capability
topology changes.

#### Scenario: Requirement is routed by primary invariant

- GIVEN a proposed or modified live requirement
- WHEN a contributor classifies that requirement
- THEN they assign it to exactly one primary sub-capability and one parent capability
- AND any cross-capability effects are recorded as secondary impacts rather than duplicate
  live owners

#### Scenario: Active proposal records routing metadata

- GIVEN an active change proposal lists a new or modified capability
- WHEN the capability bullet is authored
- THEN it MUST include `primary invariant=<...>` metadata
- AND each modified capability bullet MUST include `via=<sub-capability>` metadata

#### Scenario: Modified capability routes through a live registry entry

- GIVEN an active proposal modifies an existing capability
- WHEN the proposal sets `via=<sub-capability>`
- THEN that label MUST resolve to a sub-capability listed in the live
  `openspec/specs/<capability>/design.md` boundary doc
- AND stale or invented `via=` labels MUST fail repo-local validation

#### Scenario: Published taxonomy overview is derived from live boundary docs

- GIVEN the repository publishes a human-readable OpenSpec taxonomy overview such as
  `openspec/specs/README.md`
- WHEN that overview lists live capabilities, invariants, routing questions, or
  sub-capability ownership
- THEN the published overview MUST be derived from the live
  `openspec/specs/<capability>/design.md` boundary docs
- AND maintainers MUST NOT hand-maintain a second tracked taxonomy registry or capability
  map as independent truth

#### Scenario: Routing-signal evidence remains derived and advisory

- GIVEN maintainers inspect route coverage, hotspots, or no-history gaps for live
  sub-capabilities
- WHEN the repository generates routing-signal evidence from active or archived changes
- THEN live ownership MUST still be resolved from `openspec/specs/<capability>/design.md`
- AND historical usage MUST be projected from tracked proposal routing metadata rather than
  a second manual registry
- AND the generated signal output MUST remain advisory evidence rather than a second live
  taxonomy truth surface

#### Scenario: Work spans multiple independent primary invariants

- GIVEN a proposed work item changes requirements with more than one independent primary invariant
- WHEN those requirements are classified
- THEN the work MUST be split into separate changes or separately classified change units
  before implementation
- AND the proposal MUST NOT collapse the work into one ambiguous owner

#### Scenario: New top-level capability is introduced

- GIVEN a contributor proposes a new top-level capability
- WHEN the proposal is authored
- THEN the proposal MUST list that capability under `### New Capabilities`
- AND the change MUST include both `specs/<capability>/spec.md` and `design.md`
- AND promotion evidence MUST show an independent invariant, proof surface, and cadence or
  owner

#### Scenario: Live sub-capability ownership stays globally unique

- GIVEN live capability boundary docs publish sub-capability registries
- WHEN the repository validates the live taxonomy
- THEN each sub-capability name MUST belong to exactly one live top-level capability
- AND duplicate ownership across live boundary docs MUST fail validation
