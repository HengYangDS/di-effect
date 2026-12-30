# Proposal: Audit Store

## Why

The kit now records every read and write decision (DR-0097, DR-0098), but the only durable
destination is a JSON-lines file that is never reloaded and cannot be filtered except by
scanning the whole file. DR-0059 requires the audit records to live in an append-only store
outside the lake and outside Kubernetes. The owner chose a SQLite file as the first durable
store on 2026-12-30.

## What Changes

- Add `di_effect_governance.policy.audit_store.AuditStore`: a SQLite database of the closed
  audit record, one column per field, append-only through database triggers, WAL and full
  synchronous writes, with `record` and `find` over the existing filters.
- Add an `AuditSink` protocol in `policy.audit`; `AuditLog` becomes the in-memory sink used by
  tests and a service without a database, and its JSON-lines path form is removed.
- `GatewayService` takes `--audit-db FILE` and builds an `AuditStore`; `GatewayService.audit_sink`
  returns the sink.
- Add DR-0099 recording the decision; DR-0097 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the audit record's durable store is an append-only SQLite database, and the
  service writes its decisions there.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/audit.py`,
  `policy/audit_store.py` (new), `policy/gateway.py`, `policy/gateway_http/service.py`.
- `tests/unit/di_effect_governance/test_audit_store.py` (new); updates to
  `test_gateway_audit.py` and `test_writer_audit.py`.
- `docs/decisions/dr-0099-audit-store.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0097-gateway-read-audit.md`, `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/audit-store/` (this change).
- Out of scope: shipping to an external audit owner (object-lock bucket or audit service);
  retention periods and signing; concurrent writers from several processes; records without a
  principal, such as `/tables` discovery or unauthenticated requests (a later change).
