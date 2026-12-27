# Proposal: Gateway Edge Verifies Bearer Tokens and Serves the Read Gateway

## Why

DR-0091 put `TokenVerifier` in the kit and left discovery and JWKS fetching, key caching, the
Authorization header and HTTP statuses to the gateway edge, which did not exist. The owner
chose the gateway entry as the next item: connect `TokenVerifier` to an HTTP edge so a caller
presents a Zitadel access token and reaches `AgentReadGateway`'s table listing and read
admission.

## What Changes

- Add `di_effect_governance.policy.gateway_edge.GatewayEdge`: a stdlib WSGI app whose
  `GET /tables` lists the visible candidate tables for a purpose and whose `POST /read` admits
  one read. It requires an `Authorization: Bearer` token, verifies it with `TokenVerifier`
  against the provider discovery document and JWKS, caches the key set with a TTL, reloads it
  for an unknown key id at most once per cooldown, and maps refusals to HTTP statuses.
- Add `UnknownSigningKeyError`, a `TokenVerificationError` subclass raised by `TokenVerifier`
  when the token header's key id matches no signing key.
- Add DR-0092 recording the decision; DR-0091 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the gateway edge authenticates bearer tokens against a cached provider key
  set and serves the read gateway's table listing and read admission.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/gateway_edge.py` (new),
  `packages/di-effect-governance/src/di_effect_governance/identity/token_verification.py`,
  `tests/unit/di_effect_governance/test_gateway_edge.py` (new).
- `docs/decisions/dr-0092-gateway-edge-http.md` (new),
  `docs/decisions/dr-0091-oidc-token-verification.md`, `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`.
- Out of scope: a WSGI server deployment or container; TLS termination; audit logging; token
  introspection; write endpoints; algorithms other than RS256; a live Zitadel request.
