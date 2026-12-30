# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0099 in the record form. Done when it records the SQLite store, the
      append-only triggers, the sink interface, the removed JSON-lines form and the
      out-of-scope items, and DR-0097 carries its "(Added to by DR-0099.)" passage.

## 2. Kit change

- [x] 2.1 Add `AuditStore`. Done when records insert and are found by every filter, an update
      or delete is refused by the database, and a failed write raises `OSError`.
- [x] 2.2 Add the `AuditSink` protocol, keep `AuditLog` in memory and remove its file form.
- [x] 2.3 Wire the service. Done when `--audit-db FILE` builds an `AuditStore`,
      `GatewayService.audit_sink` returns it, and served decisions are found in the database.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the store, the append-only
      guarantee and the `--audit-db` option.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review and readiness fixes

- [x] 6.1 Close the independent review and readiness findings. Done when a duplicate
      `event_id` insert-or-replace is refused by a trigger, `synchronous=FULL` is set on every
      connection, insertion order uses a `seq` column, DR-0093 names DR-0099 as an update, the
      test closes its connection, the store types cleanly and DR-0099 names no command-like
      inline text.
