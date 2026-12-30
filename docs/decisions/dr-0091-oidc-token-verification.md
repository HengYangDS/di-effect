---
subject: di-effect:decision:oidc-token-verification
role: decision
state: canonical
decision_id: DR-0091
decision_status: accepted
date: 2026-12-27
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0087
  updated_by: [DR-0092, DR-0104]
---

# DR-0091: OIDC Access Tokens Verify Against the Provider JWKS Before the Kit Maps Their Claims

## Context

DR-0087 put the claim mapper in the kit and left token signature verification to the gateway
edge, which had no check to call. On 2026-12-27 the owner chose token verification and the
gateway entry as the next item: verify signature, issuer, audience and expiry against Zitadel's
JWKS at the edge, then hand the verified claims to `principal_from_claims`. A local probe
measured Zitadel v4.23.2's discovery, JWKS and access tokens and verified one with PyJWT 2.15.1.

## Decision

**The kit ships `di_effect_governance.identity.token_verification.TokenVerifier`, which
verifies an OIDC JWT access token against a provider JWKS and maps the verified claims to one
principal; PyJWT, installed through the `oidc` extra, performs the cryptography.**

- **Checks at the edge.** A `TokenVerifier` holds the provider issuer, the API audience, the
  JWKS keys, the allowed algorithms (default RS256), an optional clock leeway and a claim
  contract. `verify(token)` reads the unverified header, refuses an algorithm outside the
  allowed list (a blank or `none` algorithm is refused at construction), selects the one
  signing key whose `kid` equals the token header's `kid` and skips encryption keys, then checks
  the signature, issuer, audience, expiry and the required claims `exp`, `iss` and `aud`, and
  requires the contract's subject claim to be a non-empty string. `principal(token)` maps the
  verified claims with `principal_from_claims`; a claim set the mapper refuses, such as one
  without a team or with an unknown kind, raises `TokenVerificationError` too. Every failure
  raises `TokenVerificationError`, a `ValueError`; a token without a `kid`, with an unknown
  `kid` or with a `kid` naming several signing keys is refused.
- **Audience is the API audience, not a login client id.** A Zitadel ID token carries the same
  issuer, signing keys, `sub` and resourceowner claims as an access token, and its audience is
  the login client id; a verifier configured with the client id would accept an ID token. The
  audience must be the project audience the API expects (Zitadel adds it to a token when the
  `urn:zitadel:iam:org:project:id:<id>:aud` scope is requested). The probe measured an access
  token whose audience held the client id; the project-audience scope was not measured.
- **Measured Zitadel facts.** Discovery at `/.well-known/openid-configuration` named the issuer
  and `jwks_uri` `/oauth/v2/keys`; the JWKS returned two RSA keys with `use` sig, `alg` RS256
  and distinct `kid` values; the access token header was `alg` RS256 with a `kid` matching a
  JWKS key; claims were `iss`, `aud` (a list holding the client id), `sub`, `exp`, `iat`,
  `nbf`, `jti` and `urn:zitadel:iam:user:resourceowner:*`, with the expiry 43200 seconds
  after the issue time.
  PyJWT 2.15.1 verified the token and refused a wrong issuer, a wrong audience, a tampered
  signature and `alg` none.
- **Optional extra and registry.** PyJWT is the `oidc` extra of `di-effect-governance`
  (`pyjwt[crypto]>=2.15.1`, also in `all`), recorded in the shared optional package catalog as
  import path `jwt` and registered as the `oidc` integration of kind `identity`. The module
  loads `jwt` through `require_governance_dependency`, so no package file imports it statically.
  The `crypto` extra brings `cryptography`; both distributions were already in the lock as
  transitive dependencies, so the lock diff adds only the new edges.
- **What stays with the edge.** Fetching the discovery document and JWKS, caching them,
  refreshing after an unknown `kid`, reading the `Authorization` header and turning a refusal
  into an HTTP status stay at the gateway edge. The kit verifies given keys and makes no
  authorization decision, which remains `AgentReadGateway`'s.

## Alternatives Rejected

- **Home-made RSA and JWT checks on the standard library.** Verifying RS256 needs modular
  exponentiation and ASN.1 key parsing; PyJWT with cryptography is maintained and was measured
  against Zitadel's real tokens.
- **Authlib, python-jose or jwcrypto.** None is in the lock; the token check needs no OAuth
  client flow that would favour a larger framework.
- **PyJWKClient fetching the JWKS inside the kit.** It performs network I/O per call and ties
  verification to an HTTP client; the edge already owns fetching and caching the key set.
- **Verifying in the DolphinDB bridge or a new gateway service.** The bridge forwards only
  (DR-0089) and the gateway service is not built; the kit function is the part both can call.

## Consequences and Boundary

DR-0087 is updated in part: `relations.updated_by` lists DR-0091, and the passage DR-0091 adds
under Evidence and Revisit carries "(Added to by DR-0091.)" with its link; the rest of DR-0087
stays in force. The Change `oidc-token-verification` adds the verifier, the `oidc` extra, the
catalog and registry records, its tests, the data-platform requirement and the guide text. Out
of scope and unproved: a gateway service or WSGI edge; discovery and JWKS fetching, caching and
rotation while tokens are in flight; algorithms other than RS256; token introspection; a
production deployment.

## Evidence and Revisit

Measured on 2026-12-27 with ghcr.io/zitadel/zitadel:v4.23.2 and pgvector/pgvector:pg17 on one
host, and PyJWT 2.15.1 with cryptography. The ignored local evidence directory
`build/evidence/oidc-token-verification` holds `probe_token_verification.py` and
`probe-results.json`; the probe's containers, network and secret files were removed after the
run. Facts read: the Zitadel discovery, JWKS and token responses and PyJWT's verification
results.

The gateway edge verifies through this verifier with a cached JWKS by
[DR-0092](dr-0092-gateway-edge-http.md): `GatewayEdge` fetches discovery and the key
set, reloads it for an unknown `kid` (raised as `UnknownSigningKeyError`) at most once
per cooldown, and serves the read gateway over WSGI. (Added to by DR-0092.)

Revisit when Zitadel signs access tokens with another algorithm or changes the claim names;
when key rotation while tokens are in flight or token introspection is built; or when the
gateway edge service is built.

Human authorization code login is measured by
[DR-0104](dr-0104-human-authorization-code-login.md): the human ID token carries the project
audience too, so `TokenVerifier` now requires a non-empty `jti` claim, which Zitadel access
tokens carry and ID tokens do not. (Added to by DR-0104.)
