---
subject: di-effect:decision:gateway-edge-http
role: decision
state: canonical
decision_id: DR-0092
decision_status: accepted
date: 2026-12-28
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0091
  updated_by: [DR-0093, DR-0097]
---

# DR-0092: The Gateway Edge Verifies Bearer Tokens Against a Cached Provider Key Set and Serves the Read Gateway

## Context

DR-0091 gave the kit `TokenVerifier`, which verifies an OIDC access token against supplied JWKS
keys and maps the verified claims to a principal, and left discovery fetching, key caching,
the `Authorization` header and the HTTP statuses to the gateway edge, which did not exist. On
2026-12-27 the owner chose the gateway entry as the next item: connect `TokenVerifier` to an
HTTP edge. The kit already holds `AgentReadGateway` (DR-0066, updated by DR-0087), which lists
visible tables and admits one read for a principal, and `DolphinDBOAuthBridge` (DR-0089), a
stdlib WSGI app.

## Decision

**The kit ships `di_effect_governance.policy.gateway_http.edge.GatewayEdge`, a stdlib WSGI app
that authenticates each request's bearer token with `TokenVerifier` against a cached provider
key set and serves `AgentReadGateway`'s table listing and read admission.**

- **Two endpoints.** A GET on `/tables` with the query parameter `purpose` once and `candidate`
  repeated returns the candidate tables `AgentReadGateway.visible_tables` allows as a JSON
  list. A POST on `/read` with a JSON object of `table`, `purpose`, optional `read_mode`
  (default `final`) and optional `direct_bucket_uri` returns the admitted `GatewayRead` fields
  as JSON; a `direct_bucket_uri` is passed to the gateway, which refuses it. A path other than
  the two is 404 and a wrong method is 405 with an `Allow` header, both before authentication;
  the two endpoints authenticate before reading the query or the body.
- **Authentication.** The `Authorization` header must carry a `Bearer` token; the scheme is
  compared without case. The edge builds a `TokenVerifier` from its issuer, audience,
  allowed algorithms (default RS256), clock leeway and claim contract with the fetched JWKS
  keys, and calls `principal(token)`. Any `TokenVerificationError`, including a claim set the
  mapper refuses, is 401 `unauthorized` with a `WWW-Authenticate: Bearer` header. A missing
  `oidc` extra raises a dependency error, which is 503 `identity_provider_unavailable`. The
  edge logs no token or header.
- **Discovery and key cache.** Construction strips a trailing slash from the issuer. The edge
  fetches the issuer's `/.well-known/openid-configuration` and requires the document's
  `issuer` to equal the normalized issuer; it takes `jwks_uri`, requires https when the issuer
  is https, refuses redirects and any scheme other than http or https, fetches the document's
  `keys` list and builds a new verifier. The first authenticated request loads the key set;
  later requests reuse it until its age exceeds `ttl` (default 3600 seconds). A failed fetch
  keeps the cached keys in use; with no cached keys, or before `refresh_cooldown` has passed
  since a failed attempt, the response is 503 `identity_provider_unavailable`.
- **Rotation on an unknown key id.** `TokenVerifier` now raises `UnknownSigningKeyError`, a
  subclass of `TokenVerificationError`, when the token header's `kid` matches no signing key.
  On that error the edge reloads discovery and JWKS and retries verification once, at most
  once per `refresh_cooldown` (default 30 seconds). Within the cooldown, or when the token is
  still unknown after the reload, the response is 401. A missing or duplicated `kid` stays a
  plain `TokenVerificationError` and triggers no reload.
- **Statuses.** 400 `invalid_request` for a missing, blank or repeated `purpose`, a
  non-integer or negative `Content-Length`, a body that is not a JSON object with string
  `table` and `purpose`, a non-string `read_mode`, or a `ValueError` from the gateway such as
  an unknown read mode; 413 `payload_too_large` for a body over 1 MiB; 401 `unauthorized`;
  403 `access_denied` from `AgentReadGateway` with its reason; 404 `not_found`; 405
  `method_not_allowed` with `Allow`; 503 `identity_provider_unavailable`. The authorization decision stays in `AgentReadGateway`, the
  token checks stay in `TokenVerifier`, and the edge executes no query.
- **Configuration checks.** Construction refuses a blank issuer, an issuer that is not an
  http or https URL, a blank audience, and negative `ttl` or `refresh_cooldown`. A reload
  requested by a concurrent unknown-key request reuses the key set another request already
  loaded instead of refusing on the cooldown.

## Alternatives Rejected

- **PyJWKClient for the key set.** It fetches on its own schedule without the cooldown that
  bounds refreshes an unknown-key token can cause, and it does not require the discovery
  document to name the configured issuer; DR-0091 already recorded why the kit does not use it.
- **A web framework such as Flask or FastAPI.** The repository's WSGI apps are stdlib callables
  and the edge has two JSON routes; a framework adds a dependency with no need.
- **Verifying only in a reverse proxy.** The cached keys, the token check and the policy
  decision would split owners; the edge runs behind any WSGI server and is the one place that
  holds all three.
- **No refresh on an unknown key id.** A rotated signing key would be refused until the cache
  TTL expires.
- **Refreshing on every unknown key id.** A caller sending tokens with arbitrary key ids could
  drive one provider fetch per request; the cooldown bounds that.

## Consequences and Boundary

DR-0091 is updated in part: `relations.updated_by` lists DR-0092, and the passage DR-0092 adds
under Evidence and Revisit carries "(Added to by DR-0092.)" with its link; the rest of DR-0091
stays in force. The Change `gateway-edge-http` adds the edge module, `UnknownSigningKeyError`
in token verification, its tests, the data-platform requirement and the guide text. Out of
scope and unproved: a WSGI server deployment or container, TLS termination, audit logging,
token introspection, write endpoints, algorithms other than RS256, and a live Zitadel request
from the edge.

## Evidence and Revisit

Read on 2026-12-28 from the unit tests `tests/unit/di_effect_governance/test_gateway_http/edge.py`:
they sign tokens with generated RSA keys and serve the discovery document and JWKS from a stub
HTTP server on 127.0.0.1, and show a token listed as visible and admitted for a read, refusals
with their statuses, a rotated key fetched after the cooldown, cached keys kept usable while
the provider is unreachable, a failed initial load waiting for the cooldown, a duplicate key
id refused without a reload, a trailing-slash issuer normalized, a missing extra reported as
503, and invalid configurations refused. The discovery and JWKS shape
comes from the local Zitadel v4.23.2 probe recorded in DR-0091
(`build/evidence/oidc-token-verification/probe-results.json`).

The edge is served as a runnable local process by [DR-0093](dr-0093-gateway-service.md):
`GatewayService` loads a policy list file and binds `GatewayEdge` to the standard library WSGI
server, measured against a real Zitadel instance. (Added to by DR-0093.)

The gateway records each read decision in the closed audit record by
[DR-0097](dr-0097-gateway-read-audit.md): `AgentReadGateway` takes an optional `AuditLog` and
records one `allow` or `deny` record per `read()`, and `GatewayService` always gives it one
and can append the records to a JSON-lines file. (Added to by DR-0097.)

Revisit when the edge is deployed behind a real server or proxy, when key rotation needs a
per-key cache, when token introspection or write endpoints enter, or when an external audit sink is
added.
