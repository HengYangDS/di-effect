# data-platform Delta

## ADDED Requirements

### Requirement: The gateway records each read decision in the audit log

When `AgentReadGateway` is given an audit log, MUST it record one closed `AuditEvent` per read
decision: an admitted read as `allow` with the principal's fields, table, read mode, purpose,
policy version and admitting rule id, and a refused read as `deny` with its reason code. A
malformed request MUST raise `ValueError` and record nothing, and a failed log write MUST
refuse the read, which the gateway edge answers with 503 `audit_unavailable`.

#### Scenario: An admitted read is recorded with its identity, purpose, mode, policy version and rule

- GIVEN a read the policy list admits for the principal's team
- WHEN the gateway admits it with an audit log
- THEN one `allow` record MUST carry the subject, team, actor, acting-on-behalf-of, auth
  method, purpose, read mode, policy version and matched rule id and be found by the log's
  filters
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_audit.py::test_an_admitted_read_is_recorded_with_identity_purpose_mode_policy_version_and_rule

#### Scenario: A refused read is recorded with its reason code

- GIVEN a direct bucket read and a read of another team's table
- WHEN the gateway refuses each with an audit log
- THEN each MUST leave one `deny` record with reason code `direct_bucket_read` or
  `access_denied` and the principal's team
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_audit.py::test_a_refused_read_is_recorded_with_its_reason_code

#### Scenario: A malformed request records nothing and a failed log write refuses the read

- GIVEN an invalid read mode, a blank table and a log whose file cannot be written
- WHEN the gateway handles each
- THEN the malformed requests MUST raise `ValueError` with no record, the failed write MUST
  refuse the read with the log's error and the gateway edge MUST answer 503
  `audit_unavailable`
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_audit.py::test_a_malformed_request_records_nothing_and_a_failed_log_write_refuses_the_read,
  tests/unit/di_effect_governance/test_gateway_audit.py::test_the_edge_answers_503_when_the_audit_record_cannot_be_written

### Requirement: The gateway service audits its served reads

`build_service` MUST give the gateway an audit log and, with `--audit-log FILE`, append one JSON
line per record to FILE; `GatewayService.audit_log` MUST return that log. Without a file the
log MUST hold the records in memory; with a file the file IS the log and the log holds no
record in memory.

#### Scenario: The service records each served read decision in memory or in the audit file

- GIVEN a gateway service built with `--audit-log FILE`, a second one without it and a signed
  bearer token
- WHEN an admitted read and a refused read are served by the first and a read by the second
- THEN FILE MUST hold one JSON line per record of the first and its log no in-memory record,
  and the second service's log MUST hold its read's record in memory
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_audit.py::test_the_service_records_each_served_read_decision_and_appends_it_to_the_audit_file
