# ir-governance Specification

## Purpose

Intermediate representation structure and digests: deterministic canonical serialization and
content-addressed storage of pipeline IR, so that logically equal payloads have one digest.

---

## Requirements

### Requirement: Explicit Execution IR Stack

The IR governance model MUST define explicit execution artifacts for the selected target path.

#### Scenario: execution ir is explicit

- GIVEN a pipeline is compiled or exported for execution
- WHEN runtime-ready artifacts are generated
- THEN the execution layer MUST distinguish transition, ingest, warehouse execution, bounded Python
  compute, quality, metadata emission, and service projection artifacts
- AND those artifacts MUST remain downstream from semantic IR rather than replacing it

### Requirement: Substrait Logical Boundary

The target architecture contract of the quant platform MUST declare Substrait as a logical query
artifact only, and DolphinDB execution as DolphinDB-native artifacts; validating the contract MUST
report a target that declares otherwise. No Substrait plan is built: the stored logical query IR
records the SQL steps in the format `sql.steps`.

#### Scenario: substrait remains logical only

- GIVEN the target architecture contract of the quant platform
- WHEN the contract is validated
- THEN a logical query artifact other than `substrait.logical` MUST be reported
- AND a warehouse execution artifact other than the DolphinDB-native one MUST be reported, so that
  no target declares DolphinDB to execute Substrait directly

### Requirement: No Wrapper Empire Around Selected Frameworks

Selected framework integrations MUST stay thin around repo-owned artifacts and MUST NOT become local
shadow frameworks for generic platform mechanisms.

#### Scenario: selected framework is integrated through thin membrane

- GIVEN a selected upstream role anchor already covers ingest, workflow, metadata, build, dataframe,
  SQL, scheduler, or protocol mechanics
- WHEN implementation adds repo-owned code around that tool
- THEN the repo code MUST be limited to contracts, IR, lowering, membranes, projections, evidence,
  continuity drills, or proof harnesses
- AND it MUST NOT recreate the upstream tool's generic platform mechanism as a competing local
  framework

### Requirement: IR Digests Use Recursive Sorted Canonical Form

IR serialization for hashing MUST order mapping keys at every nesting level, so that logically equal
payloads serialize to the same text whatever their key insertion order. The IR digest MUST be the
SHA-256 of that text, and content-addressed storage MUST name the stored document by that digest.

#### Scenario: key order does not change the digest

- GIVEN two IR payloads that differ only in the insertion order of nested mapping keys
- WHEN each is serialized for hashing and digested
- THEN both serialized texts MUST have their keys sorted at every level
- AND both SHA-256 digests MUST be identical

#### Scenario: storing the same payload twice is idempotent

- GIVEN one pipeline IR payload
- WHEN it is written twice to content-addressed storage
- THEN both writes MUST return the same digest and the same path
- AND the stored document MUST parse back to the payload

### Requirement: Selected Frameworks Carry Role Membrane Records

Each framework selected for the data-platform target MUST be recorded with a role membrane that
states its canonical inputs, runtime outputs, proof obligations, fallback path, warm alternate, cold
exit substrate, forbidden ownership and deletion test. Validation of the target architecture MUST
report every membrane that lacks forbidden ownership or a deletion test.

#### Scenario: selected framework has role membrane

- GIVEN a framework is selected as a primary, fallback, projection, helper or compatibility surface
- WHEN its role is recorded in the target architecture
- THEN the record MUST state the inputs, outputs, obligations, fallback, alternates, forbidden
  ownership and deletion test named above

#### Scenario: an incomplete membrane is reported

- GIVEN a role membrane with no deletion test
- WHEN the target architecture is validated
- THEN validation MUST report that membrane by its identifier
