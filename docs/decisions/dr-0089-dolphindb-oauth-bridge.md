---
subject: di-effect:decision:dolphindb-oauth-bridge
role: decision
state: canonical
decision_id: DR-0089
decision_status: accepted
date: 2026-12-27
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0087
---

# DR-0089: A Thin WSGI Bridge Makes DolphinDB Client-Credentials Login Work Against Zitadel

## Context

DR-0087 recorded that DolphinDB 3.00.6 client-credentials `oauthLogin` sends no scope, Zitadel
refuses the token request for the missing scope, and the path needs a thin OAuth 2.0 bridge. On
2026-12-27 the owner chose the bridge as the next item. A stub-provider probe measured
DolphinDB's requests, and an end-to-end run against Zitadel v4.23.2 measured what the bridge
must add.

## Decision

**The kit ships `DolphinDBOAuthBridge`, a stdlib WSGI app whose `/token` path adds the scope
openid profile urn:zitadel:iam:user:resourceowner when the token request has none and whose
`/userinfo` path forwards the bearer request; it makes no authorization decision.**

- **Measured DolphinDB requests.** `oauthLogin("client credentials", …)` sends a form POST to
  `oauthTokenUri` with `client_id`, `client_secret` and `grant_type=client_credentials`, no
  scope and no Authorization header; it then sends a GET to `oauthUserUri` with the query
  `client_id` and an Authorization bearer header, and reads the field named by
  `oauthUserField` from the JSON response.
- **Scope needs `profile`.** With only openid urn:zitadel:iam:user:resourceowner the token
  step succeeded, but Zitadel userinfo returned no `preferred_username` and DolphinDB refused
  with request userName failed. With openid profile urn:zitadel:iam:user:resourceowner
  `oauthLogin` succeeded end to end.
- **Forwarding only.** The bridge passes the upstream status, content type and body through and
  forwards an Authorization header when present. A request that already has a non-empty scope
  keeps it. Other paths and methods return 404 or 405 without an upstream call; an unreachable
  upstream returns 502. The bridge logs no request body.
- **Configuration.** DolphinDB points `oauthTokenUri` at the bridge `/token` path and
  `oauthUserUri` at `/userinfo`; the bridge holds the Zitadel token URL and userinfo URL.

## Alternatives Rejected

- **Patching DolphinDB or its config to send a scope.** DolphinDB 3.00.6 offers no scope
  setting; a bridge keeps the server unmodified.
- **Calling Zitadel's userinfo directly from DolphinDB.** That part works, but one base URL for
  both calls keeps the bridge in front of provider changes and network boundaries.
- **A framework server or a dependency.** The repository already has a stdlib WSGI app pattern;
  the bridge needs no framework.
- **Validating tokens in the bridge.** The bridge makes no authorization decision; token checks
  stay at the edge.

## Consequences and Boundary

DR-0087 is updated in part: `relations.updated_by` lists DR-0089, and the passage DR-0089 adds
under Evidence and Revisit carries "(Added to by DR-0089.)" with its link; the rest of DR-0087
stays in force. The Change `dolphindb-oauth-bridge` adds the bridge, its tests, the
data-platform requirement and the guide text. Out of scope and unproved: a production runner
(container or service manager); DolphinDB's authorization-code web login through the bridge;
grant provisioning to DolphinDB teams or groups; sensitive data.

## Evidence and Revisit

Measured on 2026-12-27 with dolphindb/dolphindb:v3.00.6, ghcr.io/zitadel/zitadel:v4.23.2 and
pgvector/pgvector:pg17 on one host. The ignored local evidence directory
`build/evidence/dolphindb-oauth-bridge` holds `probe-results.json`, `stub_oidc.py`,
`stub-requests.jsonl` and `bridge_runner.py`; the probe's secret files, listener and containers
were removed after the run.

Revisit when DolphinDB sends a scope on the client-credentials grant or changes its userinfo
call; when Zitadel changes the scope names or the userinfo fields; when a production runner is
built; or when the authorization-code login is measured.
