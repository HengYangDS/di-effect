# Design: Audit Store

## Context

`AuditEvent` is the closed audit record; `AuditLog` keeps records in memory or appends one JSON
line per record to a file (DR-0097), and `find_audit_records` filters in-memory records. The
gateway and the controlled writer record their decisions into an `AuditLog` (DR-0097, DR-0098).
DR-0059 requires an append-only audit store outside the lake and outside Kubernetes. On
2026-12-30 the owner chose a SQLite file as the first durable store.

## Goals / Non-Goals

- Goals: a durable, queryable audit store with the closed record schema; append-only;
  single-host; standard library only; a sink interface the gateway and writer accept; the
  service writing there; tests; a decision record; the spec delta and guide text.
- Non-Goals: an external audit owner; retention and signing; several writer processes; records
  without a principal.

## Decisions

- **SQLite, one column per record field.** `AuditStore(path)` creates the table when missing:
  one column for each `AuditEvent` field, the pin vector and obligations as JSON text, and
  `event_id` as the primary key. `record` inserts one row; `find` selects with the same filters
  as `find_audit_records` and rebuilds closed records from the rows. `rowid` keeps insertion
  order. The file is one deployment's audit store, backed up by copying it.
- **Append-only in the database.** `BEFORE UPDATE` and `BEFORE DELETE` triggers raise, so the
  application cannot rewrite history even by mistake; `journal_mode=WAL`, `synchronous=FULL`
  and a busy timeout keep a committed record durable across a crash. A connection opens per
  call, so the store is safe to use from the edge's thread and from tests.
- **The sink interface.** `AuditSink` is a one-method protocol (`record(event)`);
  `AgentReadGateway`, `ControlledWriter` and `GatewayService` accept any sink. `AuditLog`
  stays as the in-memory sink and loses its JSON-lines form: a JSON-lines file was a stopgap
  that cannot be filtered, and two durable forms would be two answers.
- **Fail closed with one error type.** `AuditStore.record` raises `OSError` for a database
  failure, so the edge keeps answering 503 `audit_unavailable` and the writer still refuses
  the write.
- **The service.** `build_service` builds an `AuditStore` for `--audit-db FILE`, or an
  `AuditLog` in memory when no file is given; `GatewayService.audit_sink` returns it. The
  `--audit-log` JSON-lines option is removed in this change.

## Survey

`tool-survey "durable sqlite audit store for di-effect governance"` ran on 2026-12-30 before
this change: no installed Skill, library entry or CLI covers a durable store for the kit's
closed audit record; the standard library's `sqlite3` is the existing platform capability and
the kit's `AuditEvent` is the existing schema owner.

## Risks / Trade-offs

- A single SQLite file is a single-host store; an external audit owner and its retention policy
  stay out of scope.
- The JSON-lines form from DR-0097 is replaced within the same day; a deployment that already
  passed `--audit-log` must switch to `--audit-db`. No such deployment exists outside tests.
- Append-only triggers stop the application, not an administrator with the file; an object-lock
  store is the later answer.

## Migration Plan

Replace `--audit-log FILE` with `--audit-db FILE` in the service command; existing JSON-lines
files are not imported.
