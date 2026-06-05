# Delta for ir-governance

## MODIFIED Requirements

### Requirement: Selected Framework Role Membranes

Selected framework integrations MUST sit behind explicit role membranes.

#### Scenario: selected framework has role membrane

- GIVEN a framework is selected as a primary, fallback, projection, helper, or compatibility surface
- WHEN the platform records its role in target architecture or implementation planning
- THEN the role record MUST define canonical inputs, generated or runtime outputs, proof
  obligations, fallback path, warm alternate, cold exit substrate, forbidden ownership, and deletion
  test
- AND repo-owned contracts, IR, and evidence MUST remain recoverable if the framework is replaced

#### Scenario: terminal role membrane records include operational admission facts

- GIVEN the terminal architecture contract records a selected framework membrane
- WHEN that membrane is validated
- THEN it MUST include an owner domain, owner package, owner ref, role kind, support status, token
  budget note, performance note, forbidden ownership, and deletion test
- AND `current-lts` support status MUST require explicit promotion evidence refs
- AND target-design membranes MUST NOT be treated as provider execution or backend activation

## ADDED Requirements

### Requirement: Terminal IR Families Are Machine-Readable

The terminal architecture MUST expose the first system, shared, and capability IR families as
machine-readable contract records rather than prose-only design intent.

#### Scenario: terminal IR taxonomy covers both rails

- GIVEN terminal architecture contract records are built
- WHEN the IR-family set is validated
- THEN it MUST include `IntentIR`, `SubjectGraphIR`, `TransitionPlanIR`, `ExecutionIR`,
  `CarrierPublicationIR`, `NativeHotPathIR`, and `EvidenceIR` equivalents
- AND the set MUST include both system and capability rail records
- AND each IR family MUST name allowed backends and forbidden ownership
