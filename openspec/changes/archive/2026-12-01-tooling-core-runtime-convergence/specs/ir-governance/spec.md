## ADDED Requirements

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

## REMOVED Requirements

### Requirement: REQ-IR-002

**Reason**: Product behaviour restated in `ir-governance`. DR-0037 records that no Rust engine exists.

**Migration**: `IR Digests Use Recursive Sorted Canonical Form`; the Rust engine this requirement names is not in the tree.

### Requirement: Bit-Identical Recursive Sorted Hashing

**Reason**: Product behaviour restated in `ir-governance`. DR-0037 records that no Rust engine exists.

**Migration**: `IR Digests Use Recursive Sorted Canonical Form`; the Rust engine this requirement names is not in the tree.

### Requirement: Selected Framework Role Membranes

**Reason**: Product behaviour restated in `ir-governance`.

**Migration**: `Selected Frameworks Carry Role Membrane Records`.

### Requirement: Terminal IR Families Are Machine-Readable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Terminal Implementation Style Audit Is Machine-Readable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Terminal Implementation Style Pilots Are Machine-Readable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Terminal Implementation Style Examples Are Machine-Readable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Terminal Implementation Style Gates Are Machine-Readable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Terminal Contract Validation Is Executable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends.
