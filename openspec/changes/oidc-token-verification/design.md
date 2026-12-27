# Design: OIDC Token Verification at the Gateway Edge

## Context

The kit maps verified claims to a principal (`principal_from_claims`) but does not verify
tokens. The Zitadel probe measured the provider surface: discovery names the issuer and the
JWKS URI `/oauth/v2/keys`; the JWKS holds RSA RS256 signing keys with distinct `kid` values;
an access token is an RS256 JWT whose header names a JWKS `kid` and whose claims carry `iss`,
`aud`, `sub`, `exp` and the resourceowner claims.

## Goals / Non-Goals

- Goals: a small kit module that verifies an access token against a supplied JWKS and maps the
  verified claims to one principal; an optional-dependency extra with its catalog and registry
  records; a decision record; tests.
- Non-Goals: a gateway service or HTTP edge; discovery or JWKS fetching, caching and rotation;
  algorithms other than RS256; token introspection; authorization decisions.

## Decisions

- **Verification in the kit behind an optional extra.** PyJWT (`pyjwt[crypto]`) does the
  cryptography, loaded through `require_governance_dependency` for a new `oidc` integration of
  kind `identity`; no package file imports `jwt` statically. The extra, its catalog record
  (`jwt`, `pyjwt[crypto]>=2.15.1`) and the registry entry follow the existing OpenLineage and
  OpenMetadata pattern, and `all` lists every extra.
- **Keys are supplied, not fetched.** `TokenVerifier` holds the issuer, audience, JWKS keys,
  allowed algorithms (default RS256), clock leeway and claim contract. The edge fetches the
  discovery document and JWKS and constructs a verifier from them; the kit performs no network
  call, so caching and rotation stay at the edge.
- **Key selection by header `kid`.** The verifier reads the unverified header, refuses an
  algorithm outside the allowed list, selects the single signing key whose `kid` matches and
  whose use is absent or `sig`, and refuses a missing, unknown or ambiguous `kid`. It then
  checks signature, issuer, audience, expiry, the required claims `exp`, `iss`, `aud` and a
  non-empty subject claim of the contract. The configured audience is the API's project
  audience, not a login client id, so an ID token does not pass as an access token.
- **Mapping stays separate.** `verify(token)` returns the verified claims and `principal(token)`
  passes them to `principal_from_claims`, so a token whose claims lack a team or kind is
  refused by the mapper. Every failure, including a mapping refusal, raises
  `TokenVerificationError(ValueError)`.

## Risks / Trade-offs

- A verifier built from a single key set does not follow rotation; an unknown `kid` is refused
  and the edge must rebuild its verifier from a refreshed JWKS.
- Clock skew between the identity provider and the edge is the caller's choice through `leeway`.
- The probe measured RS256 only; another signing algorithm would need its algorithm added to
  `algorithms` and is unproved.

## Verification

- Unit tests sign tokens with a generated RSA key and a JWKS entry: a verified token maps to
  one principal, bad tokens are refused, key rotation selects by `kid`, an invalid principal
  claim is refused, and an invalid verifier configuration is refused.
- `openspec validate --all --strict --json`, Ruff, the type check and the governance,
  vendor-import and optional-extras tests.
- Probe evidence: `build/evidence/oidc-token-verification/probe-results.json`.
