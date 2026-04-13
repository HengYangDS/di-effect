# Delta for Quality

______________________________________________________________________

## MODIFIED Requirements

### Requirement: OpenSpec Routing Signal Evidence

Repository OpenSpec evidence surfaces MUST derive routing-signal snapshots from live
capability boundary docs and tracked change metadata so maintainers can inspect route
coverage, hotspots, and no-history gaps without redefining taxonomy truth.

#### Scenario: Routing signal report derives live and historical inputs

- GIVEN the repository generates OpenSpec routing-signal evidence
- WHEN the generator evaluates live capability coverage
- THEN it MUST resolve live capabilities and sub-capabilities from
  `openspec/specs/<capability>/design.md`
- AND it MUST project active or archived route usage from tracked `proposal.md` capability
  metadata such as `via=<sub-capability>`
- AND missing historical usage MUST be represented as signal absence rather than fabricated
  ownership

#### Scenario: Historical aliases normalize archived route history

- GIVEN a live boundary doc publishes historical aliases for one canonical sub-capability
- WHEN an archived proposal uses one of those historical alias labels
- THEN routing-signal generation MUST normalize that archived entry to the canonical live
  sub-capability
- AND the report MUST preserve that alias normalization as derived evidence rather than as
  a second truth surface

#### Scenario: Routing signal evidence distinguishes coverage gaps

- GIVEN archived or active proposal history is incomplete
- WHEN routing-signal evidence is generated
- THEN entries with no `via=` metadata MUST be reported separately from unresolved alias
  labels
- AND maintainers MUST be able to distinguish pre-routing history gaps from true unused
  live sub-capabilities

#### Scenario: Routing signal evidence is published through canonical artifact surfaces

- GIVEN repo-local policy or probe flows publish OpenSpec evidence
- WHEN they include routing-signal output
- THEN they MUST write the machine-readable artifact beneath the canonical OpenSpec
  artifact root
- AND the artifact MUST distinguish live registry coverage from historical proposal usage
- AND low or zero historical counts MUST remain advisory evidence rather than an automatic
  validation failure
