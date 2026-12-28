---
subject: di-effect:decision:zitadel-oidc-multi-team
role: decision
state: canonical
decision_id: DR-0087
decision_status: accepted
date: 2026-12-27
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0082
  updated_by: [DR-0088, DR-0089, DR-0091, DR-0095]
---

# DR-0087: Zitadel as the First-Phase OIDC Provider and the First-Phase Multi-Team Isolation Model

## Context

DR-0082 requires a new OIDC provider for the four principal kinds and multi-team isolation in
the first phase, without sensitive data. DR-0066 already owns the Git policy list, the two
minimal enforcement points and the closed audit record; the principals, rules and audit records
had no team and no claim mapping. DR-0065 measured that DolphinDB 3.00.6 signs users in with
OAuth 2.0 only, with no OIDC discovery or key surface. On 2026-12-27 the owner compared
self-hosted OIDC providers and chose Zitadel as the provider.

## Decision

**Zitadel is the first-phase OIDC provider, run as a separate, unmodified service; a team is a
Zitadel Organization; the kit carries one required team on principals, policy rules, grants and
audit records and maps verified claims to one principal; and the DolphinDB client-credentials
login needs a thin OAuth 2.0 bridge.**

- **Provider and licence boundary.** Zitadel v4.23.2 (ghcr.io/zitadel/zitadel:v4.23.2) is
  AGPL-3.0-only, with Apache-2.0 on `proto/` and `apps/docs/` and MIT on `apps/login/`,
  `packages/zitadel-client/` and `packages/zitadel-proto/`. di-effect reaches Zitadel only over
  OIDC and OAuth 2.0 HTTP endpoints and JWKS, so no di-effect code links into Zitadel; a patch
  to Zitadel's server code would need an AGPL publication or a commercial licence, and login-page
  theming stays under the MIT part.
- **Organization per team.** A team is a Zitadel Organization with its own users, domains and
  settings; shared platform principals live in a platform Organization, and a principal belongs
  to exactly one team.
- **Team on the kit model.** `Principal`, `PolicyRule`, `Grant` and `AuditEvent` each require a
  non-empty `team`. `compile_grants` copies a rule's team into every grant, and `*` as a rule's
  subject means any principal of that rule's team; there is no wildcard team.
  `AgentReadGateway` admits a rule only when the rule's team equals the principal's team, and
  `find_audit_records` filters by team.
- **Claims mapper.** `di_effect_governance.identity.claims.principal_from_claims` is a pure
  mapper from verified claims to one `Principal` with its team. It refuses a missing or blank
  subject or team, an unknown kind and an invalid agent actor. Its defaults are `sub` for the
  subject, `urn:zitadel:iam:user:resourceowner:id` for the team (returned when the scope
  `urn:zitadel:iam:user:resourceowner` is requested) and `urn:di-effect:*` for kind, actor and
  on-behalf-of; the last three need Zitadel Actions or metadata, and DR-0088 records their
  measured provider mapping.
- **DolphinDB bridge status.** A local Zitadel v4.23.2 probe showed that the token endpoint with
  an explicit scope returns a token and that `/oidc/v1/userinfo` returns `preferred_username`,
  but DolphinDB 3.00.6 client-credentials `oauthLogin` sends no scope (dict keys and an
  `oauthScope` config key were ignored) and Zitadel refuses the request with `invalid_request`
  for the missing scope. The client-credentials path therefore needs a thin OAuth 2.0 bridge
  that adds the scope to the token exchange and returns only the login name; it makes no
  authorization decision. DolphinDB's authorization-code web login against Zitadel was not
  exercised.

## Alternatives Rejected

- **Keycloak and the other self-hosted providers surveyed.** Zitadel uses PostgreSQL, smaller
  resource use and a built-in Organization model that matches one team per Organization; the
  owner chose it on 2026-12-27.
- **One Zitadel Organization with project roles per team.** One user pool and one settings set
  push tenant isolation into every consumer.
- **A wildcard team or a team taken from a request header.** Either lets a caller or a rule
  claim a team; the token's organization claim is the only source of team.
- **A DolphinDB connector change or a direct Zitadel login from DolphinDB.** DolphinDB 3.00.6
  offers no scope setting for client credentials; a separate bridge keeps the provider and
  DolphinDB unmodified.
- **Recording the provider in a new gate record beside DR-0060.** DR-0087 updates DR-0082 in
  part and stays separate from the DR-0060 gate records.

## Consequences and Boundary

DR-0082 is updated in part: `relations.updated_by` lists DR-0087, and the passage DR-0087 adds
under Evidence and Revisit carries "(Added to by DR-0087.)" with its link; the rest of DR-0082
stays in force. No requirement, package or behaviour changes beyond the Change
`identity-multi-team-zitadel`. Out of scope and unproved: deploying Zitadel or its
configuration as code; provisioning grants to DolphinDB groups, OpenMetadata teams, Kubernetes
namespaces or the gateway edge; token signature verification in the kit; row or column
filtering; sensitive data; the bridge implementation; and the Zitadel mapping for the
`urn:di-effect:*` claims.

## Evidence and Revisit

Measured on 2026-12-27 with ghcr.io/zitadel/zitadel:v4.23.2, pgvector/pgvector:pg17 and
dolphindb/dolphindb:v3.00.6 on one host. The local evidence directory
`build/evidence/zitadel-dolphindb-probe` holds `docker-compose.yml` and `probe-results.json`;
the probe's secret files and containers were removed after the run. Facts read: the Zitadel
source repository licence files, the Zitadel OIDC and Management API responses, the DolphinDB
Single Sign-On documentation and the DR-0082 and DR-0066 records in this directory.

Revisit when Zitadel changes its claim names or scopes; when DolphinDB sends a scope on the
client-credentials grant; when the DolphinDB authorization-code login or the DolphinDB bridge
is built; or when the provider is replaced.

The provider-side mapping is measured by [DR-0088](dr-0088-zitadel-organizations-and-claims.md):
Organizations per team, the resourceowner team claim, and an Actions v2 webhook that copies
`urn:di-effect:*` user metadata into claims. (Added to by DR-0088.)

The DolphinDB client-credentials path is built as a thin WSGI bridge by
[DR-0089](dr-0089-dolphindb-oauth-bridge.md): `/token` adds openid profile
urn:zitadel:iam:user:resourceowner and `/userinfo` forwards the bearer request. (Added to by
DR-0089.)

The gateway edge verifies access tokens with
[DR-0091](dr-0091-oidc-token-verification.md): the kit's `TokenVerifier` checks the JWKS
signature, algorithm, issuer, audience and expiry and maps the verified claims to a principal;
discovery and JWKS fetching stay at the edge. (Added to by DR-0091.)

The policy list projects its teams to the native owners' team declarations with
[DR-0095](dr-0095-native-owner-team-grants.md): Kubernetes Namespace manifests, OpenMetadata
team payloads and DolphinDB groups with the mapped table-level privileges. (Added to by
DR-0095.)
