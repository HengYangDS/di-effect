# Delta for ir-governance

---

## MODIFIED Requirements

### Requirement: Terminal IR Families Are Machine-Readable

The terminal architecture MUST expose the first system, shared, and capability IR families as
machine-readable contract records rather than prose-only design intent, and the reusable IR-family
record shape MUST live in shared contracts rather than a terminal-local tooling record.

#### Scenario: terminal IR taxonomy covers both rails

- GIVEN terminal architecture contract records are built
- WHEN the IR-family set is validated
- THEN it MUST include `IntentIR`, `SubjectGraphIR`, `TransitionPlanIR`, `ExecutionIR`,
  `CarrierPublicationIR`, `NativeHotPathIR`, and `EvidenceIR` equivalents
- AND the set MUST include both system and capability rail records
- AND each IR family MUST name allowed backends and forbidden ownership

#### Scenario: shared IR family record validates reusable taxonomy facts

- GIVEN terminal architecture, proof packs, provider-boundary checks, or capability topology records
  publish IR-family facts
- WHEN an IR-family row is projected or validated
- THEN the row MUST use the shared IR-family contract record
- AND the row MUST expose schema version, family id, rail, ownership description, allowed backends,
  and forbidden ownership
- AND duplicate family ids, missing required ids, unsupported rails, empty ownership, empty allowed
  backends, or empty forbidden ownership MUST fail validation
