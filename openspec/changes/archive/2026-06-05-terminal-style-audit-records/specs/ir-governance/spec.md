# Delta for ir-governance

---

## ADDED Requirements

### Requirement: Terminal Implementation Style Audit Is Machine-Readable

The terminal architecture MUST expose DI-Effect implementation style audit facts as
machine-readable contract records before broad style migration work begins, and those records MUST
distinguish pure core, effect-program, provider-handler, generated projection, local deletion,
proof closure, and forbidden coupling obligations.

#### Scenario: terminal style audit covers migration surfaces

- GIVEN terminal architecture contract records are built
- WHEN implementation style audit rows are validated
- THEN the row set MUST cover CLI, runners, services, policy, adapters, and data pipelines
- AND every row MUST name its rail, owner package, owner ref, current risk, and terminal rewrite
- AND every row MUST include pure core, effect-program, provider-handler, generated projection, and
  local mechanism deletion candidates
- AND every row MUST include proof closure and forbidden coupling facts

#### Scenario: shared style audit record validates reusable migration facts

- GIVEN terminal architecture, proof packs, or future style gates publish implementation style audit
  facts
- WHEN a style audit row is projected or validated
- THEN the row MUST use the shared implementation-style audit contract record
- AND duplicate audit ids, missing required ids, missing required surfaces, unsupported rails,
  unsupported surface kinds, empty candidate classes, missing proof closure, or missing forbidden
  coupling MUST fail validation

#### Scenario: audit records do not imply migration completion

- GIVEN a terminal implementation style audit row exists for a surface
- WHEN future migration work selects that surface
- THEN the row MAY guide pure core, effect-program, provider-handler, generated projection,
  deletion,
  and proof planning
- AND the row MUST NOT be treated as evidence that the surface has already migrated
