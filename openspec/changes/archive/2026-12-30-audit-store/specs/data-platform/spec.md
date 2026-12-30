# data-platform Delta

## ADDED Requirements

### Requirement: The audit record's durable store is an append-only SQLite database

The kit MUST provide an audit store backed by one SQLite database file: one row per closed
`AuditEvent`, the pin vector and obligations as JSON, and `find` over subject, team, actor,
purpose, policy version, read mode and the pin vector. The database MUST refuse every update
and delete, and a failed write MUST raise `OSError`.

#### Scenario: Records are stored, found and cannot be rewritten

- GIVEN an audit store file with one admitted read, one refused read and one write record
- WHEN each record is stored and then filtered
- THEN each MUST be found by its own filters in insertion order, an update or delete MUST be
  refused by the database and a failed write MUST raise `OSError`
- Acceptance:
  tests/unit/di_effect_governance/test_audit_store.py::test_records_are_stored_found_and_cannot_be_rewritten

## MODIFIED Requirements

### Requirement: The gateway service audits its served reads

`build_service` MUST give the gateway an audit sink and, with `--audit-db FILE`, build the
append-only SQLite store; `GatewayService.audit_sink` MUST return the sink. Without a file the
sink MUST hold the records in memory.

#### Scenario: The service records each served read decision in memory or in the audit file

- GIVEN a gateway service built with `--audit-db FILE`, a second one without it and a signed
  bearer token
- WHEN an admitted read and a refused read are served by the first and a read by the second
- THEN the SQLite audit store at FILE MUST hold one allow and one deny record of the first,
  and the second service's in-memory sink MUST hold its read's record
- Acceptance:
  tests/unit/di_effect_governance/test_audit_store.py::test_the_service_records_each_served_read_decision_in_the_audit_store
