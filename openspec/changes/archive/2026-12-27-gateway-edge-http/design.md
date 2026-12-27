# Design: Gateway Edge Verifies Bearer Tokens and Serves the Read Gateway

## Context

The kit has `TokenVerifier` (DR-0091), which verifies an access token against supplied JWKS
keys and maps the verified claims to a principal, and `AgentReadGateway` (DR-0066, updated by
DR-0087), which lists visible tables and admits one read. `DolphinDBOAuthBridge` (DR-0089) is
the repository's stdlib WSGI app pattern. The edge that joins the two did not exist.

## Goals / Non-Goals

- Goals: a small stdlib WSGI edge that authenticates a bearer token with `TokenVerifier`
  against a cached discovery document and JWKS, serves the read gateway's listing and read
  admission, reloads the keys for an unknown key id within a cooldown, and maps refusals to
  HTTP statuses; tests; a decision record.
- Non-Goals: a server deployment or container; TLS termination; logging or audit of requests;
  token introspection; write endpoints; algorithms other than RS256.

## Decisions

- **One WSGI app with two JSON routes.** `GatewayEdge` holds the issuer, audience, read
  gateway, algorithms, leeway, claim contract, `ttl`, `refresh_cooldown`, timeout and clock. It
  answers `GET /tables` (query parameter `purpose` once, `candidate` repeated) from
  `AgentReadGateway.visible_tables` and `POST /read` (JSON body `table`, `purpose`, optional
  `read_mode` and `direct_bucket_uri`) from `AgentReadGateway.read`. It refuses other paths
  (404) and methods (405), and authenticates before reading a body. The authorization decision
  stays in `AgentReadGateway`; the edge executes no query.
- **Bearer token to principal.** The `Authorization` header must be a `Bearer` token (scheme
  compared without case). The edge builds a `TokenVerifier` from its settings and the fetched
  keys and calls `principal(token)`; every `TokenVerificationError`, including a claim set the
  mapper refuses, is 401 with a `WWW-Authenticate: Bearer` header, and a missing `oidc` extra
  (`DependencyError`) is 503. No token or header is logged.
- **Discovery and cached key set.** Construction strips a trailing slash from the issuer. The
  first authenticated request, and a request after the cached keys are older than `ttl`
  (default 3600 seconds), fetch the issuer's `/.well-known/openid-configuration`; the
  document's `issuer` must equal the normalized issuer, and `jwks_uri` must be http or https
  and https when the issuer is https. Redirects are refused by a no-redirect opener. The JWKS
  document's `keys` list builds a new verifier. Reloads happen under a lock. A failed reload
  keeps the cached keys in use; no cached keys answers 503. No attempt happens within
  `refresh_cooldown` of an earlier attempt, successful or failed.
- **Rotation on an unknown key id.** `TokenVerifier._signing_key` raises
  `UnknownSigningKeyError` when no signing key carries the token header's `kid`; a missing or
  duplicated `kid` stays a plain `TokenVerificationError`. The edge catches the subclass,
  reloads discovery and JWKS at most once per `refresh_cooldown` (default 30 seconds) and
  retries verification once; the cooldown bounds provider fetches an arbitrary-`kid` caller
  can cause. A concurrent request that finds the key set already reloaded retries with it.
- **Statuses.** 400 `invalid_request` for a missing, blank or repeated purpose, a non-integer
  or negative `Content-Length`, a body that is not a JSON object with string `table` and
  `purpose`, a non-string `read_mode`, or a gateway `ValueError`; 413 `payload_too_large` for
  a body over 1 MiB; 401 `unauthorized`; 403 `access_denied` with the gateway's reason; 404
  `not_found`; 405 `method_not_allowed` with `Allow` (path and method are checked before
  authentication); 503 `identity_provider_unavailable`. Construction refuses a blank or
  non-http(s) issuer, a blank audience, and negative `ttl` or `refresh_cooldown`.
- **Stdlib WSGI.** Like `DolphinDBOAuthBridge`, the edge is a callable object using
  `urllib.request` for the provider fetch and no web framework; PyJWT is reached only through
  `TokenVerifier` and its `oidc` extra.

## Risks / Trade-offs

- The key cache and its lock live in one process; several WSGI workers each hold their own
  copy and each reload once per cooldown.
- A reload holds the lock during network I/O, so concurrent requests wait for it.
- Before the first key load succeeds the edge answers 503; a provider outage with cached keys
  keeps them until a reload succeeds, so a revoked key stays accepted until then.
- The edge ran only through in-process WSGI calls against a stub provider and a unit test
  clock; no live Zitadel request or server deployment was measured.

## Verification

- Unit tests in `tests/unit/di_effect_governance/test_gateway_edge.py` with a stub provider
  server on 127.0.0.1 and generated RSA keys: a bearer token lists visible tables and admits a
  read; bad tokens and denied requests get 401, 403, 400, 413, 405 and 404; a rotated key is
  fetched after the cooldown and not before; cached keys stay usable while the provider is
  unreachable and a fresh edge answers 503; a failed initial load waits for the cooldown; a
  duplicate key id is refused without a reload; a trailing-slash issuer is normalized; a
  missing extra answers 503; invalid configuration is refused. The token verification tests
  cover `UnknownSigningKeyError`.
- `openspec validate --all --strict --json`, Ruff, the type check and the governance,
  vendor-import and optional-extras tests.
