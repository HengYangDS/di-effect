# Delta for ir-governance

---

## ADDED Requirements

### Requirement: Terminal Implementation Style Gates Are Machine-Readable

The terminal architecture MUST expose DI-Effect implementation style gates as machine-readable
contract records. Each gate MUST bind style examples to allowed edge refs, forbidden pattern refs,
enforcement refs, proof-tool refs, negative fixture refs, deletion tests, and support-claim facts.

#### Scenario: terminal style gates cover parser, adapter, and capability boundaries

- GIVEN terminal architecture contract records are built
- WHEN implementation style gate rows are validated
- THEN the row set MUST include CLI parser shell, provider adapter, and data pipeline runtime
  binding gates
- AND every row MUST name its gate id, rail, surface kind, gate mode, owner package, and owner ref
- AND every row MUST include example refs, allowed edge refs, forbidden pattern refs, enforcement
  refs, proof-tool refs, negative fixture refs, deletion test, and support claim facts

#### Scenario: shared style gate record validates reusable policy facts

- GIVEN terminal architecture, style gates, or future proof-lane projections publish implementation
  style gate facts
- WHEN a style gate row is projected or validated
- THEN the row MUST use the shared implementation-style gate contract record
- AND duplicate gate ids, missing required ids, missing required surfaces, unsupported rails,
  unsupported surface kinds, unsupported gate modes, empty enforcement refs, empty proof refs, empty
  negative fixtures, empty forbidden pattern refs, or unsupported support claim MUST fail validation

#### Scenario: style gates stay below semantic authority

- GIVEN a style gate row references a parser shell, provider adapter, or runtime binding surface
- WHEN future policy work activates a concrete lint or proof implementation
- THEN the gate MAY select existing proof tools, boundary checks, and negative fixtures
- AND the gate MUST NOT make parser shells, provider adapters, scheduler DAGs, or provider configs
  semantic authorities
- AND style gates MUST NOT be treated as evidence that every semantic leak is detected as of
  2026-06-06
