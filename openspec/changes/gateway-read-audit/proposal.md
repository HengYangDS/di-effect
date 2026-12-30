# Proposal: Gateway Read Audit

## Why

First-phase multi-team isolation reaches the gateway edge: `GatewayEdge` authenticates a
bearer token and `AgentReadGateway` admits or refuses each read per team (DR-0091 to DR-0093).
The kit already has the closed `AuditEvent` record (DR-0066), but the gateway builds none: an
admitted read and a refused read leave no record, so the platform cannot say who read which
table, for which purpose, under which policy version. DR-0092 and DR-0093 both list audit
logging as out of scope.

## What Changes

- Add `AuditLog` in `di_effect_governance.policy.audit`: a thread-safe append-only log of
  `AuditEvent` records, filtering through `find_audit_records`, optionally appending one JSON
  line per record to a file.
- `AgentReadGateway` takes an optional `audit` log and records one `AuditEvent` for every read
  decision: `allow` with the matched rule id, or `deny` with a reason code; a malformed request
  raises `ValueError` and records nothing; a failed log write refuses the read.
- `GatewayService` gives its gateway an `AuditLog` and accepts `--audit-log FILE` to append the
  records to a JSON-lines file.
- Add DR-0097 recording the decision; DR-0092 and DR-0093 are updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the gateway records each read decision in the closed audit record.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/audit.py`,
  `policy/gateway.py`, `policy/gateway_http/service.py`.
- `tests/unit/di_effect_governance/test_gateway_audit.py` (new) and updates to the gateway
  service tests.
- `docs/decisions/dr-0097-gateway-read-audit.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0092-gateway-edge-http.md`, `docs/decisions/dr-0093-gateway-service.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/gateway-read-audit/` (this change).
- Out of scope: an external audit sink or shipping to one; recording unauthenticated (401)
  requests; recording `/tables` discovery; write decisions of `ControlledWriter`; request
  logging; token introspection.
