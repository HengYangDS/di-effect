---
subject: di-effect:decision:gateway-read-audit
role: decision
state: canonical
decision_id: DR-0097
decision_status: accepted
date: 2026-12-30
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0092
  updated_by: [DR-0098, DR-0099]
---

# DR-0097: The Gateway Records Each Read Decision in the Closed Audit Record

## Context

First-phase multi-team isolation runs through `GatewayEdge` and `GatewayService`, which
authenticate a bearer token and call `AgentReadGateway.read()` (DR-0091 to DR-0093). The kit
already owns the closed `AuditEvent` record and `build_audit_record` (DR-0066), but the
gateway built no record: an admitted or refused read left no trace of who read which table,
for which purpose or under which policy version. DR-0092 and DR-0093 both listed audit
logging as out of scope. On 2026-12-30 the owner chose the gateway read audit as the next
block of the multi-team work.

## Decision

**`AgentReadGateway.read()` records one closed `AuditEvent` for every read decision in the
`AuditLog` it is given, and `GatewayService` always gives it one.**

- **Record size and place.** `AgentReadGateway(policy, at=None, audit=None)` keeps its two
  existing arguments and adds an optional `audit: AuditLog`. With a log, `read()` records
  exactly one record per decision before returning or raising. `GatewayEdge` is unchanged, so
  a direct caller of the gateway is audited the same way as the HTTP edge; a gateway built
  without a log records nothing.
- **Allowed read.** `decision` `allow`, `action` `read`, `resource_type` `table`, `dataset_id`
  the normalized table, the requested `read_mode`, the normalized `purpose`, `policy_version`
  from the policy list, `matched_rule_id` the first rule that admits the read, and `subject`,
  `team`, `actor`, `acting_on_behalf_of` and `auth_method` from the principal. `input_pins` is
  empty: the gateway decides before any snapshot is pinned.
- **Refused read.** `decision` `deny`, `reason_code` `direct_bucket_read` for a direct bucket
  request or `access_denied` when no rule of the principal's team admits the read, with the
  same other fields and no matched rule.
- **Malformed request.** `read()` checks the read mode, table and purpose before deciding, so
  a `ValueError` records nothing. The direct bucket refusal follows that check, so a direct
  bucket request with an invalid read mode, table or purpose now raises the `ValueError`
  instead of `AccessDeniedError`.
- **Log and fail-closed rule.** `di_effect_governance.policy.audit.AuditLog(path=None)` is a
  thread-safe log with two forms. Without a path it keeps records in memory and `find` filters
  them with `find_audit_records`. With a path the file is the log: each record is one JSON line
  (`to_payload()`, sorted keys) appended and flushed, and nothing stays in memory, so a
  long-running service does not grow with every read. A failed append raises, leaves no record
  and truncates any partly written line back to the previous size, so the next append starts a
  fresh line.
- **Edge on a failed audit write.** The read is not admitted, and `GatewayEdge` answers 503
  `{"error": "audit_unavailable"}` instead of letting the error become a bare 500.
- **Service.** `build_service` gives the gateway an `AuditLog` and accepts `--audit-log FILE`;
  `GatewayService.audit_log` returns that log. The WSGI handler stays quiet and adds no access
  log.
- **Read modes move to the audit module.** `READ_MODES` now lives in `policy.audit`, the
  module that validates it; `policy.gateway` imports it, so the existing importers of
  `gateway.READ_MODES` keep working and the two modules no longer import each other in a
  cycle.

## Alternatives Rejected

- **Record in `GatewayEdge`.** The edge cannot build an `allow` record with its rule id and
  policy version without repeating the gateway's decision, and a direct gateway caller would
  go unaudited.
- **Record in `GatewayService`.** A service that wraps the edge could not see the refused
  read's reason code or the admitting rule, and a failure to record would come after the
  decision.
- **Keep the log only in memory.** The service could report nothing after a restart; the JSON
  lines file is the minimal durable trail without building an external sink. Keeping the
  in-memory list beside the file would grow with every read served, so the file replaces it.
- **Continue a read when the log write fails.** A read without its audit record defeats the
  record; the gateway refuses it instead.
- **Record `/tables` and 401 requests.** The closed record requires a subject and team, which
  an unauthenticated request does not carry; discovery is not a read decision.

## Consequences and Boundary

DR-0092 and DR-0093 are updated in part: each lists DR-0097 under `relations.updated_by`, and
the passage DR-0097 adds under Evidence and Revisit carries "(Added to by DR-0097.)" with its
link; the rest of both records stays in force. The Change `gateway-read-audit` adds
`AuditLog`, the recording in `AgentReadGateway`, the `--audit-log` option, its tests, the
data-platform requirement and the guide text. Out of scope and unproved: shipping records to an
external audit sink or storing them beyond the JSON-lines file of the running service;
recording unauthenticated (401) requests, `/tables` discovery or malformed requests; the write
decisions of `ControlledWriter`; request logging; token introspection.

## Evidence and Revisit

Read on 2026-12-30 from the unit tests in
`tests/unit/di_effect_governance/test_gateway_audit.py`: an admitted read leaves one `allow`
record with subject, team, actor, purpose, read mode, policy version, matched rule id and an
empty pin vector, found by `team`, `purpose`, `read_mode`, `subject` and `policy_version`
filters; a direct bucket read and another team's table leave `deny` records with reason codes
`direct_bucket_read` and `access_denied`; an invalid read mode, a blank table and a blank
purpose raise `ValueError` and record nothing; a log whose file path cannot be opened refuses
the read with `OSError` and keeps no record; the gateway edge answers 503 `audit_unavailable`
for that read; and a `GatewayService` built with `--audit-log FILE` serves one allow and one
deny for two HTTP requests and writes one JSON line per record to the file, while a service
built without a file keeps its record in memory. Facts read: `policy/audit.py` (`AuditEvent`, `build_audit_record`,
`find_audit_records`), `policy/gateway.py` (`AgentReadGateway.read`), `policy/gateway_http`
(`edge.py`, `service.py`), and DR-0066, DR-0092 and DR-0093.

The other minimal enforcement point records its write decisions in the same closed record by
[DR-0098](dr-0098-writer-audit.md): `ControlledWriter.admit_write` records one `allow` or
`deny` record per decision, and the record's read mode now belongs to a read record only.
(Added to by DR-0098.)

The durable store is the append-only SQLite database of
[DR-0099](dr-0099-audit-store.md): `AuditStore` replaces the JSON-lines form of `AuditLog` and
the service writes there with `--audit-db FILE`. (Added to by DR-0099.)

Revisit when an external audit owner is built; when `/tables` or unauthenticated requests must
be recorded; or when the service runs with several workers.
