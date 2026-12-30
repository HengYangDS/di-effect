# Design: Human Authorization Code Login

## Context

DR-0091 and DR-0092 built `TokenVerifier` and the gateway edge against machine-user tokens and
stated that the verifier audience must be the project audience because a Zitadel ID token carries
only the login client id. Measured on 2026-12-31 against local Zitadel v4.23.2
(`build/evidence/zitadel-human-login/ticket.out`): the authorization request
`/oauth/v2/authorize` redirects to the login UI with an `authRequest` id; a session created by
`POST /v2/sessions` with the user's login name and password (`201`, `sessionId` and
`sessionToken`) and finalized by `POST /v2/oidc/auth_requests/{id}` with a login-client PAT
(`session.link` permission; the admin machine PAT was refused with 403) returns a `callbackUrl`
with the code; `POST /oauth/v2/token` with `grant_type=authorization_code` and the app's basic
credentials returns an ID token and an access token. With app access token type
`OIDC_TOKEN_TYPE_JWT` both are RS256 JWTs signed by the same key. Both carry the same `aud`
list: the client id and the project id. The access token carries `jti` and the kind claim
appended by the Actions v2 `preaccesstoken` webhook (which was called with a signature); the ID
token carries `amr`, `at_hash`, `auth_time`, `azp` and `sid` and no `jti`, and it does not carry
the kind claim.

## Goals / Non-Goals

- Goals: refuse an ID token presented as an access token at the verifier; tests; a decision
  record; the spec delta and guide text.
- Non-Goals: the login UI, the webhook service, provider configuration as code, refresh tokens
  and logout.

## Decisions

- **Require `jti`.** `TokenVerifier.verify` adds `jti` to the required claims and refuses a
  blank or non-string `jti` with `TokenVerificationError`. An RFC 9068 JWT access token
  requires `jti`; Zitadel access tokens carry it for machine and human flows, and Zitadel ID
  tokens do not. This separates the two tokens even when their `aud` lists are equal.
- **No ID-token claim blacklist.** Refusing specific ID-token claims (`at_hash`, `amr`, `azp`,
  `sid`) would depend on optional OIDC claims; requiring the access token's own identifier is
  the positive contract.
- **What stays as measured.** The human access token reaches the gateway as a JWT only when the
  Zitadel app sets access token type `OIDC_TOKEN_TYPE_JWT`; its `aud` includes the project id,
  and the kind claim comes from the Actions v2 webhook and the user's metadata. The gateway
  service and edge need no change: they already build the verifier with the configured audience.

## Survey

`tool-survey "Zitadel human authorization code login probe and kit handling"` ran on
2026-12-31: no installed Skill, library or CLI covers the Zitadel login flow or the ID-token
check; the standard library and PyJWT already in use cover the probe and the claim check.

## Risks / Trade-offs

- A provider whose access tokens omit `jti` would be refused; the kit targets Zitadel, whose
  JWT access tokens carry it.
- The human flow was measured through the Zitadel session API, not a browser; the login UI
  pages were not exercised.

## Migration Plan

None: one verifier rule and its tests.
