---
subject: di-effect:decision:audit-store
role: decision
state: canonical
decision_id: DR-0099
decision_status: accepted
date: 2026-12-30
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: [DR-0093, DR-0097]
---

# DR-0099: The Audit Record's Durable Store Is an Append-Only SQLite Database

## Context

DR-0097 and DR-0098 made the gateway and the controlled writer record every decision in the
closed `AuditEvent`. The only durable destination was `AuditLog(path=FILE)`: one JSON line per
record, never reloaded, not filterable except by scanning the file. DR-0059 requires an
append-only audit store outside the lake and outside Kubernetes. On 2026-12-30 the owner chose
a SQLite file as the first durable store for the audit records.

## Decision

**The durable audit store is one SQLite database file holding the closed record, one column
per field, append-only through database triggers; the gateway and the writer write to it
through one sink interface.**

- **Store.** `di_effect_governance.policy.audit_store.AuditStore(path)` creates the database,
  the `audit_events` table and its triggers when missing. The table has one column per
  `AuditEvent` field, derived from the record's attributes rather than listed by hand:
  a `seq` INTEGER PRIMARY KEY AUTOINCREMENT column comes first and `event_id` is unique,
  `output_snapshot` is an integer, `input_pins` and `obligations` are JSON text, and the other
  fields are text. `record(event)` inserts one row; `find` takes the same filters as
  `find_audit_records` (subject, team, actor, purpose, policy version, read mode and the whole
  pin vector) and returns the closed records in insertion order by `seq`. Each call opens its
  own connection with `synchronous=FULL`, a five-second busy timeout, and the database runs in
  WAL mode.
- **Append-only.** Three triggers on `audit_events` raise an abort: a before-update trigger, a
  before-delete trigger and a before-insert trigger that fires when the new row's `event_id`
  is already stored, so even an insert-or-replace cannot rewrite a stored record.
- **One error type.** A SQLite error during construction, insert or query is raised as
  `OSError`, so the gateway edge keeps answering 503 `audit_unavailable` and the controlled
  writer still refuses the write on a failed append.
- **Sink interface.** `AuditSink` in `policy.audit` is a one-method protocol (`record(event)`).
  `AgentReadGateway`, `ControlledWriter` and `GatewayService` accept any sink; `AuditLog`
  stays as the in-memory sink for tests and for a service run without a database.
- **The JSON-lines form is removed.** `AuditLog(path)` and the service's `--audit-log FILE`
  option are gone: a JSON-lines file cannot be filtered or reloaded, and two durable forms
  would be two answers. The service takes `--audit-db FILE`, builds an `AuditStore` there and
  returns it as `GatewayService.audit_sink`; without the option it keeps an in-memory
  `AuditLog`.

## Alternatives Rejected

- **Keep the JSON-lines file as the durable store.** The file is never reloaded and a query
  scans every line; a second durable form beside SQLite would be a second answer.
- **A DolphinDB table as the audit store.** DR-0059 keeps the audit store outside the lake, so
  the lake's own engine cannot be its home.
- **An external object-lock bucket or audit service now.** No such resource exists yet; the
  owner chose the local SQLite file first.
- **Let the application enforce append-only.** A trigger in the database refuses an update or
  delete even when a caller or a bug tries it.
- **Several writer processes sharing the database.** Out of scope for this change; the WAL and
  busy timeout leave room for it later.

## Consequences and Boundary

DR-0093 and DR-0097 are updated in part: each lists DR-0099 under `relations.updated_by`, and
the passage DR-0099 adds under Evidence and Revisit carries "(Added to by DR-0099.)" with its
link; the rest of both records stays in force, including the record fields, the fail-closed
rule and the 503 answer. The Change `audit-store` adds the store, the sink interface, the `--audit-db` option,
its tests, the data-platform requirement and the guide text. Out of scope and unproved:
shipping records to an external audit owner; retention periods and signing; several writer
processes; records without a principal, such as `/tables` discovery or unauthenticated
requests; importing an existing JSON-lines file.

## Evidence and Revisit

Read on 2026-12-30 from the unit tests in
`tests/unit/di_effect_governance/test_audit_store.py`: three records (an allowed read, a denied
read and a write) are found by team, subject, actor, policy version, read mode and the whole
pin vector, in insertion order, and the same file read through a new `AuditStore` returns them;
an update, a delete and an insert-or-replace executed directly on the database raise with the
append-only message; a record written to a read-only database file raises `OSError`, as does
constructing
a store in a missing directory; and a `GatewayService` built with `--audit-db FILE` records one
allow and one deny for two served HTTP requests in the database, while a service built without
it keeps its record in memory. Facts read: `policy/audit.py` (`AuditEvent`, `AuditSink`,
`AuditLog`), `policy/gateway.py` (`AgentReadGateway`, `ControlledWriter`),
`policy/gateway_http/service.py`, and DR-0059, DR-0097 and DR-0098.

Revisit when an external audit owner is built; when retention or signing is set; when records
without a principal must be stored; or when the service runs with several worker processes.
