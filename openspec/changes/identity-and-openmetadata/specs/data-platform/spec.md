# data-platform Delta

## ADDED Requirements

### Requirement: Policy list compiles to native grants

The kit MUST model the four principal kinds (person, workload run, service account, agent) and a
declarative policy list (subject, actions, resource, conditions, obligations). `compile_grants`
MUST project the same grants to every native owner, with no runtime general decision point. An
agent MUST carry its subject and actor; an unknown action, condition, principal kind or a repeated
rule id MUST be refused.

#### Scenario: Every native owner gets the same grants as the policy list

- GIVEN a policy list with a reader rule and a writer rule
- WHEN grants are compiled
- THEN every native owner MUST receive the same grant set as the list
- Acceptance:
  tests/unit/di_effect_governance/test_policy_declaration.py::test_every_native_owner_gets_the_same_grants_as_the_policy_list

#### Scenario: An agent principal and invalid policy declarations are refused

- GIVEN an agent, the other principal kinds, and invalid rules
- WHEN they are built
- THEN an agent MUST carry distinct subject and actor and invalid rules MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_principals.py::test_an_agent_principal_carries_its_subject_and_actor,
  tests/unit/di_effect_governance/test_principals.py::test_the_four_principal_kinds_validate_their_fields,
  tests/unit/di_effect_governance/test_policy_declaration.py::test_the_policy_list_refuses_invalid_rules

### Requirement: The gateway refuses direct bucket reads

The agent read gateway MUST show a principal only the candidate tables its policy allows for the
purpose, MUST admit a read of an allowed table with its read mode and the policy version, and MUST
refuse any other read and a direct bucket or file path read.

#### Scenario: A reader sees only allowed tables

- GIVEN a policy list allowing one agent two tables for research
- WHEN the gateway lists visible tables or reads a table
- THEN only allowed tables and purposes MUST be admitted and the rest refused
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_reader_sees_only_allowed_tables,
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_gateway_read_admits_allowed_tables_and_refuses_others

#### Scenario: A direct bucket read is refused

- GIVEN a principal making a read with a direct object-storage URI or the direct path helper
- WHEN the gateway admits the read
- THEN it MUST refuse with access denied
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_direct_bucket_read_is_refused

### Requirement: The controlled writer is prefix-only

The controlled writer MUST admit a write only from its service account under its declared prefix.
A write from any other principal or to a path outside the prefix MUST be refused.

#### Scenario: An over-reaching write is refused

- GIVEN a controlled writer for one catalog, its service account, an agent and two targets
- WHEN a write is admitted
- THEN the in-prefix write MUST be admitted and the outside-prefix write and the agent write
  MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_an_over_reaching_write_is_refused_and_the_writer_is_prefix_only

### Requirement: The audit record carries minimal identity, purpose, policy version, read mode and pins

The audit record MUST be a closed record carrying subject, actor, purpose, policy version, read
mode and the input pin vector plus the minimal identity, binding and decision fields. It MUST have
no free-form payload, so raw values cannot enter it, and filters MUST find records by each minimal
field and the pin vector.

#### Scenario: An audit record carries identity, purpose, policy version, read mode and pins

- GIVEN an admitted read with a pin vector
- WHEN the audit record is built and filtered
- THEN it MUST carry the minimal fields and be found by each filter
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_carries_identity_purpose_policy_version_read_mode_and_pins,
  tests/unit/di_effect_governance/test_audit_records.py::test_audit_filters_find_records_by_each_minimal_field_and_pin_vector

#### Scenario: A closed audit record refuses invalid values

- GIVEN an unknown decision, read mode or an extra field
- WHEN the record is built
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_refuses_invalid_values_and_has_no_open_payload
