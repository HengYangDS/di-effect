---
subject: di-effect:decision:human-authorization-code-login
role: decision
state: canonical
decision_id: DR-0104
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0091
---

# DR-0104: Human Authorization Code Login and the Required jti Claim

## Context

DR-0087 and DR-0088 measured Zitadel v4.23.2 with machine users only and left human user login
through the authorization code flow unproved. DR-0091 assumed a Zitadel ID token carries only the
login client id as its audience, so a verifier configured with the project audience would refuse
it. On 2026-12-31 a local Zitadel v4.23.2 probe measured a human login
(`build/evidence/zitadel-human-login/ticket.out`): an authorization request to
`/oauth/v2/authorize` redirects to the login UI with an `authRequest` id; a session created by
the sessions endpoint with the user's login name and password returns `201` with a `sessionId`
and `sessionToken`; finalizing the auth request through its callback endpoint returns a `callbackUrl`
with the code, and that call needs a login-client PAT with the `session.link` permission (the
admin machine PAT was refused with 403); the token endpoint with
`grant_type=authorization_code` returns an ID token and an access token. With app access token
type `OIDC_TOKEN_TYPE_JWT` both are RS256 JWTs signed by the same key and both carry the same
`aud` list: the client id and the project id. The access token carries `jti` and the kind claim
the Actions v2 `preaccesstoken` webhook appended from the user's metadata (the webhook was
called with a signature); the ID token carries `amr`, `at_hash`, `auth_time`, `azp` and `sid`,
no `jti`, and no kind claim.

## Decision

**The gateway verifier requires a non-empty `jti` claim, so a human ID token that shares the
issuer, signing key and audience is refused as an access token.**

- **Rule.** `TokenVerifier.verify` adds `jti` to its required claims and refuses a blank or
  non-string `jti` with `TokenVerificationError`. An RFC 9068 JWT access token requires `jti`;
  Zitadel access tokens carry it for machine and human flows and Zitadel ID tokens do not.
- **Human login path as measured.** A Zitadel app with grant type authorization code and access
  token type `OIDC_TOKEN_TYPE_JWT` issues a JWT access token for a human user whose `aud`
  includes the project id, whose `sub` is the user id, whose team claim is the resourceowner
  Organization id and whose kind claim comes from user metadata through the Actions v2
  `preaccesstoken` webhook. The gateway edge and service need no change: they build the verifier
  with the configured audience.
- **No ID-token claim blacklist.** Refusing optional OIDC claims such as `at_hash`, `amr` or
  `azp` would depend on claims the provider may omit; requiring the access token's own
  identifier is the positive contract.

## Alternatives Rejected

- **Relying on the audience alone, as DR-0091 assumed.** The probe showed the human ID token
  carries the project audience too, so the audience does not separate the two tokens.
- **Refusing ID-token-only claims.** Those claims are optional in OIDC; a provider that omits
  them would let an ID token through, and an access token that happens to carry one would be
  refused wrongly.
- **Token introspection or opaque access tokens.** The gateway verifies JWTs against the JWKS
  offline; introspection is a separate boundary.

## Consequences and Boundary

DR-0091 is updated in part: `relations.updated_by` lists DR-0104, and the passage DR-0104 adds
under Evidence and Revisit carries "(Added to by DR-0104.)" with its link; the rest of DR-0091
stays in force, and its audience statement is corrected by this record. The Change
`human-authorization-code-login` adds the `jti` requirement, its test, the spec delta and the
guide text. Out of scope and unproved: the login UI pages, the webhook HTTP service, provider
configuration as code, refresh tokens and logout, and machine-user tokens carrying `jti` (taken
from DR-0091).

## Evidence and Revisit

Measured on 2026-12-31 with ghcr.io/zitadel/zitadel:v4.23.2 and pgvector/pgvector:pg17 on one
host. The ignored local evidence directory `build/evidence/zitadel-human-login` holds
`probe_human_login.py`, `webhook_sink.py`, `run_probe.sh`, `ticket.out` and `ticket.log`; the
probe's secret files and containers were removed after the run.

Revisit when Zitadel changes the access token or ID token claims, when refresh tokens or logout
enter, or when the webhook service or provider configuration as code is built.
