# Delta for ir-governance

---

## ADDED Requirements

### Requirement: Terminal Implementation Style Examples Are Machine-Readable

The terminal architecture MUST expose DI-Effect implementation style guide examples as
machine-readable contract records. Each example MUST preserve the full implementation flow from
declaration through Chronicle fact and MUST identify allowed edge work, forbidden patterns, proof
refs, deletion tests, and support-claim facts.

#### Scenario: terminal style examples cover parser, adapter, and capability surfaces

- GIVEN terminal architecture contract records are built
- WHEN implementation style example rows are validated
- THEN the row set MUST include CLI, adapter, and data pipeline examples
- AND the row set MUST include system, shared, and capability rail examples
- AND every row MUST name its example id, rail, surface kind, owner package, and owner ref
- AND every row MUST include declaration, artifact envelope, typed IR, effect program, injected
  handler environment, result, evidence bundle, and Chronicle fact refs
- AND every row MUST include allowed edge refs, forbidden patterns, proof refs, deletion test, and
  support claim facts

#### Scenario: shared style example record validates reusable guide facts

- GIVEN terminal architecture, style gates, or future migration docs publish implementation style
  example facts
- WHEN a style example row is projected or validated
- THEN the row MUST use the shared implementation-style example contract record
- AND duplicate example ids, missing required ids, missing required rails, missing required
  surfaces, unsupported rails, unsupported surface kinds, broken implementation flow, empty proof
  refs, empty forbidden patterns, or unsupported support claim MUST fail validation

#### Scenario: examples constrain parser and adapter semantic ownership

- GIVEN a style example row exists for a CLI parser shell or provider adapter
- WHEN future code changes use that example as a style gate
- THEN parser shells MAY own parsing, config projection, and command registry lookup only
- AND provider adapters MAY own SDK payload mapping, credentials, sessions, and provider retry only
- AND parser shells or provider adapters MUST NOT own domain semantics, contract truth, or Chronicle
  facts
- AND style examples MUST NOT be treated as evidence that the represented surface has migrated
