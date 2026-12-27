# Design: Zitadel OIDC Provider and First-Phase Multi-Team Isolation

## Context

DR-0082 requires a new OIDC provider for the four principal kinds and multi-team isolation in the
first phase. DR-0066 already owns the policy list, the two minimal enforcement points and the
closed audit record; it has no team and no claim mapping. DR-0065 measured that DolphinDB 3.00.6
signs users in with OAuth 2.0 and has no OIDC discovery or key surface. On 2026-12-27 the owner
chose Zitadel (self-hosted, AGPL-3.0-only with MIT and Apache-2.0 exceptions in its repository).
This Change adds the kit-owned model, mapping and boundaries and probes the DolphinDB side; it
does not deploy an identity provider.

## Goals / Non-Goals

- Goals: one team on every principal, rule, grant and audit record; a pure claim-to-principal
  mapping; the gateway, grants and audit team-scoped; a decision record for the provider and
  model; a measured answer on DolphinDB `oauthLogin` against Zitadel.
- Non-Goals: running Zitadel in production or declaring its configuration as code; deploying
  grants to DolphinDB groups, OpenMetadata teams, Kubernetes namespaces or the gateway edge;
  verifying token signatures in the kit; row or column filtering; sensitive data; a bridge
  service unless the probe shows it is needed; OpenMetadata's and DolphinDB's own sign-in setup.

## Decisions

- **Zitadel is a separate, unmodified service.** di-effect reaches it only over OIDC/OAuth 2.0
  HTTP endpoints and JWKS. The AGPL-3.0-only obligation is triggered by modifying Zitadel and
  letting users interact with the modified version over a network; an unmodified service leaves
  di-effect code unaffected. The repository's `apps/login/` is MIT and its `proto/` and
  `apps/docs/` are Apache-2.0, so login-page theming does not change the boundary. If a patch is
  ever needed, either publish it under AGPL or buy a commercial licence; the design keeps the
  integration at the HTTP boundary so no di-effect code links into Zitadel.
- **One Organization per team, plus a platform Organization.** A team is a Zitadel Organization
  with its own users, domains and settings; shared platform principals (the controlled writer,
  gateway, workload accounts and agents) live in a platform Organization. A principal belongs to
  exactly one team. Rejected alternative: one Organization with project roles per team, which
  leaves one user pool and one settings set and pushes tenant isolation into every consumer.
- **The token's organization claim is the only source of team.** The claim-to-principal mapper
  takes verified claims and returns one `Principal` with its team; a team never comes from a
  request parameter, a header or a policy rule. The mapper refuses a missing or unknown kind, a
  missing team, and an agent whose actor is missing or equals its subject. Claim names are
  configuration values with defaults from the probe: the probe measured that Zitadel returns the
  Organization id as `urn:zitadel:iam:user:resourceowner:id` when the scope
  `urn:zitadel:iam:user:resourceowner` is requested, so a Zitadel claim-name change is a
  configuration change and not a code change. The `urn:di-effect:*` kind, actor and
  on-behalf-of claims need Zitadel Actions or metadata and were not measured.
- **Team is required on rules and grants.** `PolicyRule.team` is required and `*` as subject
  means any principal of that rule's team. `Grant.team` carries the rule's team to every native
  owner. There is no wildcard team: a rule that admits every team cannot be expressed.
- **The gateway isolates teams before purpose.** `AgentReadGateway` admits a rule only when the
  rule's team equals the principal's team; a rule naming the same subject in another team does
  not admit it, and the refusal does not name another team's table. The controlled writer is
  unchanged; its service account lives in the platform team.
- **Audit records carry the team.** `AuditEvent` gains a required `team` and `find_audit_records`
  filters by it, so a record can be attributed to one team without reading the subject.
- **DolphinDB is reached by OAuth 2.0, not OIDC.** DolphinDB `oauthLogin` supports the
  authorization code, implicit and client credentials grants with an authorization URI, a token
  URI and a userinfo URI whose field names the login. The probe tries a local Zitadel instance as
  that provider and records whether the userinfo endpoint accepts DolphinDB's token and returns
  a stable login name. The probe ran a local Zitadel instance as that provider: Zitadel's token
  endpoint with an explicit scope returned a token and `/oidc/v1/userinfo` returned
  `preferred_username`, but DolphinDB 3.00.6 client-credentials `oauthLogin` sends no scope (dict
  keys and an `oauthScope` config key are ignored) and Zitadel refuses the request with
  `invalid_request` for the missing scope. A thin OAuth 2.0 bridge is therefore needed for the
  client-credentials path: it adds the scope to the exchange with Zitadel and returns only the
  login name, and it makes no authorization decision, so DR-0066's no-runtime-decision-point rule
  stands. DolphinDB's authorization-code web login against Zitadel was not exercised. Team
  isolation on DolphinDB is a group per team compiled from the grants; provisioning it is
  deployment work.
- **DR-0087 records the provider and model.** It updates DR-0082 in part and stays separate from
  DR-0060's gate records.

## Risks / Trade-offs

- AGPL: a future patch to Zitadel's server code would require publishing that patch or buying a
  commercial licence; the HTTP-only boundary keeps di-effect code clear, but this is a legal
  judgement for the owner.
- The DolphinDB client-credentials path needs the bridge until DolphinDB sends a scope; the
  `urn:di-effect:*` claims need provider-side mapping that the probe did not build.
- The new required fields break the internal constructors of `Principal`, `PolicyRule`, `Grant`
  and `AuditEvent`; every existing caller and test is updated in the same Change.
- One Zitadel instance is a single point of failure for sign-in; high availability of the
  provider is deployment work outside this Change.
- Zitadel's community is smaller than Keycloak's; the kit depends on its HTTP contract and
  claim names, so a provider swap later changes configuration and the mapper defaults only.

## Verification

- Unit tests for the team on principals, rules, grants and audit records, the gateway's
  cross-team refusal and the claim mapper's refusals.
- `openspec validate --all --strict --json` and the lane's format and documentation checks.
- The DolphinDB probe writes its configuration, server logs and result to the ignored local
  evidence directory; the DR-0087 record states what was observed.
