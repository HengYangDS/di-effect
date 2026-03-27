# Delta for Governance

---

## MODIFIED Requirements

### Requirement: Capability Taxonomy Governance

The repository OpenSpec taxonomy MUST remain MECE under dynamic change load by routing
each live requirement to exactly one primary sub-capability and exactly one parent
current-truth capability, using primary invariant first, structured proposal routing
metadata, and documented split or merge scorecards for promotion decisions.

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

#### Scenario: New top-level capability is introduced

- GIVEN a contributor proposes a new top-level capability
- WHEN the proposal is authored
- THEN the proposal MUST list that capability under `### New Capabilities`
- AND the change MUST include both `specs/<capability>/spec.md` and `design.md`
- AND promotion evidence MUST show an independent invariant, proof surface, and cadence or
  owner
