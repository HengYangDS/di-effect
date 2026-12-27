# Proposal: Runnable Gateway Service

## Why

DR-0092 built `GatewayEdge` as a stdlib WSGI app and left a server deployment out of scope, so
the edge ran only in process during tests. On 2026-12-28 the owner asked whether the
orchestrator connects `TokenVerifier` to a real gateway service and delegated the choice of
form. The kit has no runnable gateway service, no policy list loader from a file and no entry
point that serves the edge over HTTP.

## What Changes

- Add `di_effect_governance.policy.gateway_service.GatewayService` and a module entry point
  `python -m di_effect_governance.policy.gateway_http.service` that load a JSON policy list file,
  build the gateway edge and serve it on the standard library WSGI server.
- Add `PolicyRule.from_payload` and `PolicyList.from_payload`, the inverse of `to_payload`,
  which refuse unknown keys and malformed values.
- Add DR-0093 recording the decision and a live Zitadel v4.23.2 run; DR-0092 is updated in
  part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the kit provides a runnable gateway service that loads a policy list file
  and serves the gateway edge over HTTP.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/gateway_http/service.py` (new),
  `packages/di-effect-governance/src/di_effect_governance/policy/gateway_http/edge.py` (moved),
  `packages/di-effect-governance/src/di_effect_governance/policy/gateway_http/__init__.py` (new),
  `packages/di-effect-governance/src/di_effect_governance/policy/declaration.py`,
  `tests/unit/di_effect_governance/test_gateway_service.py` (new).
- `docs/decisions/dr-0093-gateway-service.md` (new),
  `docs/decisions/dr-0092-gateway-edge-http.md`, `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`.
- Out of scope: a container or compose deployment; TLS termination; several worker processes;
  audit logging; token introspection; write endpoints; a Zitadel project-audience access token.
