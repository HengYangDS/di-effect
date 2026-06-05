# Delta for ir-governance

---

## ADDED Requirements

### Requirement: Terminal Implementation Style Pilots Are Machine-Readable

The terminal architecture MUST expose first-subject DI-Effect implementation style pilot records for
at least one system rail subject and one capability rail subject before broad style migration work
begins. Each record MUST preserve the full BP-034 implementation flow from declaration through
Chronicle fact and MUST distinguish pure core, provider-handler, generated projection, forbidden
coupling, deletion-test, migration-status, and support-claim facts.

#### Scenario: terminal style pilots cover both rails

- GIVEN terminal architecture contract records are built
- WHEN implementation style pilot rows are validated
- THEN the row set MUST include one system rail pilot subject and one capability rail pilot subject
- AND every row MUST name its pilot id, rail, subject ref, owner package, and owner ref
- AND every row MUST include declaration, artifact envelope, typed IR, effect program, injected
  handler environment, result, evidence bundle, and Chronicle fact refs
- AND every row MUST include pure core, provider-handler, generated projection, forbidden coupling,
  deletion test, migration status, and support claim facts

#### Scenario: shared style pilot record validates reusable first-subject facts

- GIVEN terminal architecture, style gates, or migration proof surfaces publish implementation style
  pilot facts
- WHEN a style pilot row is projected or validated
- THEN the row MUST use the shared implementation-style pilot contract record
- AND duplicate pilot ids, missing required ids, missing required rails, unsupported rails, empty
  implementation-flow refs, empty proof refs, unsupported migration status, or unsupported support
  claim MUST fail validation

#### Scenario: pilot records do not imply migration completion

- GIVEN a terminal implementation style pilot row exists for a subject
- WHEN migration work selects that subject
- THEN the row MAY guide declaration, artifact envelope, typed IR, effect program, handler
  environment, result, evidence, Chronicle, deletion, and proof planning
- AND the row MUST NOT be treated as evidence that the subject has already migrated
- AND framework refs in the row MUST remain provider-handler or target refs unless separate
  promotion evidence admits current runtime support
