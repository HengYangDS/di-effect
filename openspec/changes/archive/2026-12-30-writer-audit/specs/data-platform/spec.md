# data-platform Delta

## ADDED Requirements

### Requirement: The controlled writer records each write decision in the audit log

When `ControlledWriter` is given an audit log, MUST it record one closed `AuditEvent` per write
decision: an admitted write as `allow` with the writer's declaration and the principal's
identity fields, the catalog and the target, and a refused write as `deny` with reason code
`not_writer_account` or `outside_prefix`. A malformed target MUST raise `ValueError` and record
nothing, and a failed log write MUST refuse the write.

#### Scenario: An admitted write is recorded with its declaration and target

- GIVEN a controlled writer with its purpose and policy version and its service account
- WHEN the writer admits an in-prefix target with an audit log
- THEN one `allow` record MUST carry the subject, team, purpose, policy version, catalog and
  target, no read mode and the empty pin vector, and be found by the log's filters
- Acceptance:
  tests/unit/di_effect_governance/test_writer_audit.py::test_an_admitted_write_is_recorded_with_its_declaration_and_target

#### Scenario: A refused write is recorded with its reason code

- GIVEN an agent principal and a target outside the declared prefix
- WHEN the writer refuses each with an audit log
- THEN each MUST leave one `deny` record with reason code `not_writer_account` or
  `outside_prefix` and the principal's team
- Acceptance:
  tests/unit/di_effect_governance/test_writer_audit.py::test_a_refused_write_is_recorded_with_its_reason_code

#### Scenario: A malformed target records nothing and a failed log write refuses the write

- GIVEN a target with a `..` segment, a target with an empty segment and a log whose file cannot
  be written
- WHEN the writer handles each
- THEN the malformed targets MUST raise `ValueError` with no record and the failed write MUST
  refuse the write with the log's error
- Acceptance:
  tests/unit/di_effect_governance/test_writer_audit.py::test_a_malformed_target_records_nothing_and_a_failed_log_write_refuses_the_write

## MODIFIED Requirements

### Requirement: The audit record carries minimal identity, purpose, policy version, read mode and pins

The audit record MUST be a closed record carrying subject, team, actor, purpose, policy version
and the input pin vector plus the minimal identity, binding and decision fields. A read mode
belongs to a read record: it MUST be a read mode when present, required when the action is
`read` and absent otherwise. The record MUST have no free-form payload, and filters MUST find
records by each minimal field, the team and the pin vector.

#### Scenario: An audit record carries identity, purpose, policy version, read mode and pins

- GIVEN an admitted read with a pin vector
- WHEN the audit record is built and filtered
- THEN it MUST carry the minimal fields including the team and be found by each filter
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_carries_identity_purpose_policy_version_read_mode_and_pins,
  tests/unit/di_effect_governance/test_audit_records.py::test_audit_filters_find_records_by_each_minimal_field_and_pin_vector,
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_carries_the_team

#### Scenario: A read mode belongs to a read record

- GIVEN a record whose action is `read` without a read mode, a read record with an invalid
  mode and a write record without a mode
- WHEN the record is built
- THEN the first two MUST be refused and the write record MUST be accepted without a mode
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_a_read_mode_belongs_to_a_read_record

#### Scenario: A closed audit record refuses invalid values

- GIVEN an unknown decision, read mode or an extra field
- WHEN the record is built
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_refuses_invalid_values_and_has_no_open_payload
