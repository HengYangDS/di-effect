# data-platform Delta

## MODIFIED Requirements

### Requirement: Policy list compiles to native grants

The kit MUST model the four principal kinds (person, workload run, service account, agent), the
one team each principal belongs to, and a declarative policy list (subject, team, actions,
resource, conditions, obligations). `compile_grants` MUST project the same grants, each carrying
its team, to every native owner, with no runtime general decision point. An agent MUST carry its
subject and actor; an unknown action, condition, principal kind, a missing team or a repeated
rule id MUST be refused.

#### Scenario: Every native owner gets the same grants as the policy list

- GIVEN a policy list with a reader rule and a writer rule for one team
- WHEN grants are compiled
- THEN every native owner MUST receive the same grant set as the list and every grant MUST carry
  the rule's team
- Acceptance:
  tests/unit/di_effect_governance/test_policy_declaration.py::test_every_native_owner_gets_the_same_grants_as_the_policy_list,
  tests/unit/di_effect_governance/test_policy_declaration.py::test_every_native_owner_gets_the_same_team_scoped_grants_as_the_policy_list

#### Scenario: An agent principal and invalid policy declarations are refused

- GIVEN an agent, the other principal kinds, and invalid rules
- WHEN they are built
- THEN an agent MUST carry distinct subject and actor, a principal and a rule without a team MUST
  be refused, and invalid rules MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_principals.py::test_an_agent_principal_carries_its_subject_and_actor,
  tests/unit/di_effect_governance/test_principals.py::test_the_four_principal_kinds_validate_their_fields,
  tests/unit/di_effect_governance/test_principals.py::test_a_principal_requires_a_team,
  tests/unit/di_effect_governance/test_policy_declaration.py::test_the_policy_list_refuses_invalid_rules,
  tests/unit/di_effect_governance/test_policy_declaration.py::test_a_rule_requires_a_team_and_grants_carry_it

### Requirement: The gateway refuses direct bucket reads

The agent read gateway MUST show a principal only the candidate tables its policy allows for the
purpose and the principal's team, MUST admit a read of an allowed table with its read mode and the
policy version, MUST refuse any other read including a table allowed only to another team, and
MUST refuse a direct bucket or file path read.

#### Scenario: A reader sees only allowed tables

- GIVEN a policy list allowing one agent two tables for research
- WHEN the gateway lists visible tables or reads a table
- THEN only allowed tables and purposes MUST be admitted and the rest refused
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_reader_sees_only_allowed_tables,
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_gateway_read_admits_allowed_tables_and_refuses_others

#### Scenario: A principal never sees another team's table

- GIVEN rules of two teams naming the same subject and allowing different tables
- WHEN a principal of one team lists visible tables or reads the other team's table
- THEN only its own team's tables MUST be admitted and the other team's table MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_principal_never_sees_another_teams_table

#### Scenario: A direct bucket read is refused

- GIVEN a principal making a read with a direct object-storage URI or the direct path helper
- WHEN the gateway admits the read
- THEN it MUST refuse with access denied
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_direct_bucket_read_is_refused

### Requirement: The audit record carries minimal identity, purpose, policy version, read mode and pins

The audit record MUST be a closed record carrying subject, team, actor, purpose, policy version,
read mode and the input pin vector plus the minimal identity, binding and decision fields. It MUST
have no free-form payload, so raw values cannot enter it, and filters MUST find records by each
minimal field, the team and the pin vector.

#### Scenario: An audit record carries identity, purpose, policy version, read mode and pins

- GIVEN an admitted read with a pin vector
- WHEN the audit record is built and filtered
- THEN it MUST carry the minimal fields including the team and be found by each filter
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_carries_identity_purpose_policy_version_read_mode_and_pins,
  tests/unit/di_effect_governance/test_audit_records.py::test_audit_filters_find_records_by_each_minimal_field_and_pin_vector,
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_carries_the_team

#### Scenario: A closed audit record refuses invalid values

- GIVEN an unknown decision, read mode or an extra field
- WHEN the record is built
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_refuses_invalid_values_and_has_no_open_payload

## ADDED Requirements

### Requirement: Verified OIDC claims map to one principal and one team

The kit MUST map verified OpenID Connect claims to exactly one principal of the four kinds and
exactly one team, taking the team only from the verified token's organization claim, and MUST
refuse claims with a missing or unknown principal kind, a missing team, or an agent whose actor is
missing or equals its subject. Signature, issuer, audience and expiry verification belong to the
edge that verifies the token; the mapper MUST NOT admit a principal without a team.

#### Scenario: Verified claims map to one principal and one team

- GIVEN verified claims for each of the four principal kinds with a team claim
- WHEN the claims are mapped
- THEN the principal kind, subject, team and agent actor and on-behalf fields MUST be returned
- Acceptance:
  tests/unit/di_effect_governance/test_oidc_claims.py::test_verified_claims_map_to_one_principal_and_one_team

#### Scenario: Invalid claims are refused

- GIVEN claims with an unknown principal kind, a missing team, or an agent actor equal to its
  subject
- WHEN the claims are mapped
- THEN each claim set MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_oidc_claims.py::test_claims_without_a_team_or_with_an_invalid_agent_are_refused
