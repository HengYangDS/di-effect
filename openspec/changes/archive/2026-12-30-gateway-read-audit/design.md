# Design: Gateway Read Audit

## Context

`AgentReadGateway.read()` in `di_effect_governance.policy.gateway` is the kit's read
enforcement point: it refuses a direct bucket read, refuses a read no rule of the principal's
team grants with `AccessDeniedError`, and returns a `GatewayRead` with the policy version.
`GatewayEdge` in `policy.gateway_http.edge` verifies the bearer token and maps it to a
`Principal` (subject, team, actor, on-behalf-of, auth method), then calls `gateway.read()`.
`GatewayService` in `policy.gateway_http.service` binds the edge to the stdlib WSGI server.
`di_effect_governance.policy.audit` already holds the closed `AuditEvent` record and
`build_audit_record`, which carries subject, team, actor, purpose, policy version, read mode,
decision and the input pin vector; its boundary says it emits to no audit sink. DR-0066
records the two minimal enforcement points; DR-0092 and DR-0093 list audit logging as out of
scope.

## Goals / Non-Goals

- Goals: one closed audit record per read decision at the gateway; an append-only log the
  service can read and optionally persist as JSON lines; tests; a decision record; the spec
  delta and guide text.
- Non-Goals: an external audit sink or shipping the log to it; recording unauthenticated
  (401) requests, `/tables` discovery or malformed requests; write decisions of
  `ControlledWriter`; request logging; token introspection.

## Decisions

- **Record at the gateway, not at the edge.** `AgentReadGateway` is the enforcement point and
  holds the policy version and the rule that admitted the read. `read()` takes an optional
  `audit: AuditLog | None`; with a log it records exactly one `AuditEvent` per decision.
  `GatewayEdge` is unchanged, so a direct caller of the gateway is audited the same way as the
  HTTP edge. A gateway built without a log (every existing test and caller) records nothing.
- **One record per decision, built from the closed record.** Allow: `decision` `allow`,
  `action` `read`, `resource_type` `table`, `dataset_id` the normalized table, the requested
  `read_mode`, the normalized `purpose`, `policy_version` from the policy list,
  `matched_rule_id` the first admitting rule, and `subject`, `team`, `actor`,
  `acting_on_behalf_of` and `auth_method` from the principal. Deny: `decision` `deny`,
  `reason_code` `direct_bucket_read` or `access_denied`, no matched rule. `input_pins` is the
  empty vector: the gateway decides before any snapshot is pinned.
- **Malformed requests record nothing.** `read()` validates the read mode, table and purpose
  before deciding, so a `ValueError` (400 at the edge) is a refused request, not a decision.
  The direct bucket refusal now follows that validation, so a direct bucket request with an
  invalid read mode raises the `ValueError` instead of `AccessDeniedError`.
- **The log is the sink boundary and fails closed.** `AuditLog(path=None)` is thread-safe.
  Without a path it keeps records in memory and finds them through `find_audit_records`. With
  a path the file is the log: it appends one JSON line per record (`AuditEvent.to_payload()`)
  and keeps nothing in memory, so a long-running service does not grow with every read. A
  failed append raises, leaves no record and truncates a partly written line back. The error
  propagates: the read is not admitted, and `GatewayEdge` answers 503
  `{"error": "audit_unavailable"}`.
- **The service always audits.** `build_service` gives the gateway an `AuditLog`, with the
  file from `--audit-log FILE` when given, and exposes it as `GatewayService.audit_log`. The
  WSGI handler stays single-threaded and quiet: no access log is added.
- **Unchanged surfaces.** The 401 response, `/tables`, the response body and the existing
  gateway and edge interfaces keep their behaviour.

## Survey

`tool-survey "gateway read audit record sink for the di-effect governance gateway edge"` ran
on 2026-12-30 before this change: no installed Skill, library entry or CLI covers a sink for
the kit's closed audit record; the kit's own `AuditEvent` and `find_audit_records` are the
existing owner and are extended here.

## Risks / Trade-offs

- The JSON-lines file is an append-only trail, not reloaded into memory on start; filtering
  covers the records of the running process. An external sink and a durable store stay with
  the audit owner.
- A failed append refuses the read, so a full disk stops reads; this is the fail-closed
  choice.
- `/tables` and 401 responses leave no record; the closed record requires a subject and team,
  which an unauthenticated request does not carry.

## Migration Plan

None: the gateway's default is no log and its signatures only gain an optional argument.
