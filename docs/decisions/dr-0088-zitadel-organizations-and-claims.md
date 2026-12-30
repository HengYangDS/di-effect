---
subject: di-effect:decision:zitadel-organizations-and-claims
role: decision
state: canonical
decision_id: DR-0088
decision_status: accepted
date: 2026-12-27
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0087
  updated_by: [DR-0103, DR-0106]
---

# DR-0088: Zitadel Organizations, User Metadata and Actions v2 Claim Mapping Measured

## Context

DR-0087 made Zitadel the first-phase OIDC provider with one Organization per team and a pure
claims mapper whose defaults include `urn:di-effect:principal_kind`, `urn:di-effect:actor` and
`urn:di-effect:on_behalf_of`. It left the provider-side mapping unmeasured: those claims needed
Zitadel Actions or metadata. On 2026-12-27 the owner chose the Zitadel-side Organization and
claims work as the next phase. A local Zitadel v4.23.2 instance with PostgreSQL measured the
provider configuration.

## Decision

**The team claim comes from the user's Organization through the resourceowner scope; the
kind, actor and on-behalf-of claims come from user metadata whose keys equal the claim names,
copied by an Actions v2 webhook; and the kit owns only the payload-to-response mapping.**

- **Organization per team.** An Organization created through the Management API holds the
  team's users. A machine user created in the team-a Organization with the organization header
  received tokens whose `urn:zitadel:iam:user:resourceowner:id` claim was the team-a Organization
  id, with the mono name and primary domain claims, when the token request asked for the scope
  `urn:zitadel:iam:user:resourceowner`. The id token, the JWT access token and the userinfo
  response all carried the claim; no Action was needed for the team.
- **Metadata keys equal the claim names.** Zitadel accepted user metadata keys containing
  colons, such as the kind claim name. The Management API stores and returns the value
  base64-encoded. Actions v1 saw the decoded value; Actions v2 sends the base64 value in
  `user_metadata`.
- **Actions v2 is the chosen mapping path.** A `rest_call` target with an execution on the
  `preaccesstoken` and `preuserinfo` functions receives a JSON payload and returns
  `append_claims`; Zitadel appended the claims to the id token, access token and userinfo.
  Actions v1 also worked: an embedded script whose function name equals the action name, on the
  Complement Token flow with numeric flow id 2 and trigger ids 5 and 4, runs for the user's own
  Organization. Actions v1 is deprecated and sunset in ZITADEL V5, so the design uses v2.
  Actions v2 targets and executions are instance-level. When both versions set one claim, the
  later value is skipped and a log claim records the collision.
- **Local targets need the deny list relaxed.** Creating a target pointing at a local address
  returned `Errors.Target.DeniedURL` because the default HTTP client deny list blocks localhost
  and private ranges; a local test instance with the deny list set to one unrelated host name
  accepted the target.
- **The kit maps the payload.** `di_effect_governance.identity.zitadel_actions.action_claims_response`
  turns a token-function payload into `append_claims` for the contract's kind, actor and
  on-behalf-of claims, decoding base64 and refusing invalid, empty or duplicate values. The
  webhook service, signature check and provider deployment stay deployment work.

## Alternatives Rejected

- **Actions v1 embedded script.** It worked and needed no service, but Zitadel V5 removes it.
- **Setting the team claim through an Action.** The resourceowner scope already returns the
  Organization id in every token and userinfo response.
- **Metadata keys without the claim name.** Keys equal to the claim names keep one name across
  metadata, claim and mapper; a translation table would be a second place to change.
- **A webhook that trusts the payload without a signature check in the kit.** Signature
  verification belongs to the webhook service and was not built here.

## Consequences and Boundary

DR-0087 is updated in part: `relations.updated_by` lists DR-0088, and the passage DR-0088 adds
under Evidence and Revisit carries "(Added to by DR-0088.)" with its link; the rest of DR-0087
stays in force. The Change `zitadel-org-and-claims` adds the kit mapping and updates the
data-platform spec and the governance guide. Out of scope and unproved: human user login through
the authorization code flow; HMAC verification of the Zitadel signature header; a webhook
service; provider configuration as code; per-Organization rollout; the DolphinDB OAuth 2.0
bridge.

## Evidence and Revisit

Measured on 2026-12-27 with ghcr.io/zitadel/zitadel:v4.23.2 and pgvector/pgvector:pg17 on one
host. The ignored local evidence directory `build/evidence/zitadel-org-claims` holds
`probe-results.json`, `probe_org_claims.py`, `claims_webhook.py` and `webhook-requests.jsonl`;
the probe's secret files, listener and containers were removed after the run. Documentation
read: the Zitadel Actions usage guide, the Complement Token flow page, the Actions v2 API
service proto and the test-actor Actions v2 runbook.

Revisit when Zitadel changes the Actions v2 payload or response shape; when the signature check
or webhook service is built; when human login is measured; or when the provider is replaced.

The Actions v2 webhook signature is verified with
[DR-0103](dr-0103-zitadel-webhook-signature.md): `verify_action_signature` accepts the call
only when a `v1` part of the `Zitadel-Signature` header equals HMAC-SHA256 over the timestamp, a
dot and the raw body under the target signing key within the tolerance. (Added to by DR-0103.)

The provider configuration is applied as code by
[DR-0106](dr-0106-zitadel-configuration-as-code.md): `apply_zitadel_configuration` searches
the Organizations, project, OIDC app and Actions v2 target by name, creates what is missing
and sets the execution. (Added to by DR-0106.)
