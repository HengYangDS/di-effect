## REMOVED Requirements

### Requirement: No Wrapper Empire Around Selected Frameworks

**Reason**: The enforceable part of this requirement — a repo-owned function may not be a second
passthrough that only forwards its parameters to another module — is already one bound requirement
of `layer-direction` ("Governed Runtime Capabilities Use Canonical Owners Directly", scenario
"governed surface reuses the canonical owner directly"). The rest — that repo code "MUST NOT
recreate the upstream tool's generic platform mechanism as a competing local framework" — is a
judgment no test can falsify, and stating it here would give one fact two sources.

**Migration**: The wrapper mechanism stays in `layer-direction`'s spec and its acceptance test
`tests/unit/repository/test_layer_direction.py::test_a_forwarding_wrapper_is_reported`. A change
that adds an integration of a selected framework is reviewed for the shadow-framework judgment; no
test asserts it, and no runtime rule changes with this removal.

## MODIFIED Requirements

### Requirement: Explicit Execution IR Stack

The IR governance model MUST define explicit execution artifacts for the selected target path: the
target contract MUST declare the seven kinds the execution layer distinguishes, in that order, and
validation MUST report a contract that lacks one. The contract MUST carry those kinds beside its
logical query boundary in one projection.

#### Scenario: execution ir is explicit

- GIVEN the selected target's architecture contract
- WHEN its projection and its validation are read
- THEN the execution layer MUST distinguish transition, ingest, warehouse execution, bounded Python
  compute, quality, metadata emission, and service projection artifacts, in that order
- AND a contract that omits one of those kinds MUST be reported by its validation
- AND the contract MUST keep those kinds beside its logical query boundary in the same projection
- Acceptance: tests/unit/di_effect_data/platform/test_target_architecture.py::test_the_target_declares_exactly_the_seven_execution_artifact_kinds, tests/unit/di_effect_data/platform/test_target_architecture.py::test_a_target_missing_an_execution_artifact_is_reported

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
- Acceptance: tests/unit/di_effect_data/platform/test_target_architecture.py::test_a_non_substrait_logical_artifact_is_reported, tests/unit/di_effect_data/platform/test_target_architecture.py::test_a_non_native_warehouse_execution_artifact_is_reported, tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_build_query_logical_ir_from_sql_step

### Requirement: IR Digests Use Recursive Sorted Canonical Form

IR serialization for hashing MUST order mapping keys at every nesting level, so that logically equal
payloads serialize to the same text whatever their key insertion order. The IR digest MUST be the
SHA-256 of that text, and content-addressed storage MUST name the stored document by that digest.

#### Scenario: key order does not change the digest

- GIVEN two IR payloads that differ only in the insertion order of nested mapping keys
- WHEN each is serialized for hashing and digested
- THEN both serialized texts MUST have their keys sorted at every level
- AND both SHA-256 digests MUST be identical
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_key_order_does_not_change_the_digest

#### Scenario: storing the same payload twice is idempotent

- GIVEN one pipeline IR payload
- WHEN it is written twice to content-addressed storage
- THEN both writes MUST return the same digest and the same path
- AND the stored document's path MUST name that digest
- AND the stored document MUST parse back to the payload
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_write_cas_json_is_deterministic, tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_binds_one_digest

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
- Acceptance: tests/unit/di_effect_data/platform/test_target_architecture.py::test_every_role_membrane_states_its_full_record

#### Scenario: an incomplete membrane is reported

- GIVEN a role membrane with no deletion test
- WHEN the target architecture is validated
- THEN validation MUST report that membrane by its identifier
- Acceptance: tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_validation_reports_incomplete_role_membranes
