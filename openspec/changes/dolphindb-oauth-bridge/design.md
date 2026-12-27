# Design: DolphinDB OAuth 2.0 Bridge

## Context

DR-0087 and the earlier probe showed DolphinDB 3.00.6 `oauthLogin` client credentials failing
against Zitadel v4.23.2 with `invalid_request` for a missing scope. A stub-provider probe
measured the exact request shape, and an end-to-end run measured what the bridge needs.

## Goals / Non-Goals

- Goals: a small WSGI app in the governance identity package that makes DolphinDB's
  client-credentials `oauthLogin` work against Zitadel; a decision record; tests.
- Non-Goals: a production runner or container; authorization-code web login; token validation
  in the bridge; grant provisioning.

## Decisions

- **Bridge paths match DolphinDB configuration.** DolphinDB sends a form POST with `client_id`,
  `client_secret` and `grant_type=client_credentials` and no scope or Authorization header to
  `oauthTokenUri`, then a bearer GET to `oauthUserUri`. The bridge serves `/token` and
  `/userinfo`; the operator points DolphinDB at those paths.
- **Scope is added only when the request has none.** `DolphinDBOAuthBridge.scope` defaults to
  `openid profile urn:zitadel:iam:user:resourceowner`. The probe showed that without `profile`
  Zitadel's userinfo returns no `preferred_username` and DolphinDB refuses with `request
  userName failed`; with it `oauthLogin` succeeds.
- **Forwarding only.** The bridge passes the upstream status, content type and body through,
  forwards an Authorization header if DolphinDB sent one, refuses other paths and methods,
  answers 502 when the upstream is unreachable, and logs no request body.
- **Stdlib WSGI.** The app is a callable object using `urllib.request` for the upstream call,
  like the existing WSGI app in the repository; no new dependency.

## Risks / Trade-offs

- The bridge carries client credentials in its forwarded body and does not log them; a
  production runner must keep access to its logs and network bounded.
- The probe ran the bridge with wsgiref on localhost; a production runner is not built.
- A request that already carries a scope is forwarded as given; a caller with scope choice can
  ask for one without `profile` and then fail at userinfo.

## Verification

- Unit tests for scope addition, scope preservation, userinfo forwarding, wrong path or method,
  upstream error status and unreachable upstream.
- `openspec validate --all --strict --json`, Ruff and the governance tests.
- Probe evidence: `build/evidence/dolphindb-oauth-bridge/probe-results.json`.
