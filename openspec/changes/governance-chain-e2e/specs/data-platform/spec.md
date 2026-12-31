# data-platform Delta

## ADDED Requirements

### Requirement: The governance chain is accepted end to end on one host

The repository MUST provide a Zitadel Compose stack on loopback and service tests that run the
governance chain against the real systems: the Zitadel configuration, the claims webhook, the
gateway service over HTTPS with multiple workers and the audit store, and the three team
provisions.

#### Scenario: The gateway serves a Zitadel token over TLS and records audit rows

- GIVEN the Zitadel stack started on loopback and the configuration applied with
  `apply_zitadel_configuration`, a machine user whose kind claim comes from a
  signature-checked Actions v2 webhook, and the gateway service running over TLS with two
  workers and an audit database
- WHEN the gateway receives `/tables` and `/read` requests with the machine token, a request
  for a table the policy list does not allow and a request without a token
- THEN `/tables` MUST list only the allowed table, `/read` MUST succeed for the allowed table
  and refuse the other with 403, the request without a token MUST receive 401, and the audit
  store MUST hold an allow row and a deny row for the machine subject and team
- Acceptance:
  tests/services/governance/test_governance_chain.py::test_the_gateway_serves_a_zitadel_token_over_tls_and_records_audit_rows

#### Scenario: The team provisions apply to DolphinDB and OpenMetadata from one policy list

- GIVEN one policy list with a team and a rule, and the DolphinDB and OpenMetadata systems on
  this host
- WHEN the DolphinDB and OpenMetadata provisioners apply the policy list's projections and then
  apply them again
- THEN DolphinDB MUST hold the team's group and its grant, OpenMetadata MUST hold the team
  with the team's display name, and the second apply MUST report nothing new
- Acceptance:
  tests/services/heavy/test_governance_provisions.py::test_the_team_provisions_apply_to_dolphindb_and_openmetadata

#### Scenario: The team provisions apply to Kubernetes from one policy list

- GIVEN one policy list with a team and a rule, and the OrbStack Kubernetes cluster on this host
- WHEN the Kubernetes provisioner applies the policy list's Namespace manifest and then applies
  it again
- THEN Kubernetes MUST hold the team's namespace with the team annotation, and the second apply
  MUST report the namespace unchanged
- Acceptance:
  tests/services/heavy/test_governance_provisions.py::test_the_team_provisions_apply_to_kubernetes
