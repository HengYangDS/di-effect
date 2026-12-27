# Design: Zitadel Organizations, User Metadata and Actions v2 Claim Mapping

## Context

DR-0087 made Zitadel the first-phase OIDC provider with one Organization per team and a pure
claim-to-principal mapper whose defaults include `urn:di-effect:principal_kind`,
`urn:di-effect:actor` and `urn:di-effect:on_behalf_of`. The provider-side mapping was unproved.
On 2026-12-27 a local Zitadel v4.23.2 probe measured Organization creation, a team machine user,
the token claims, user metadata and Actions v1 and v2.

## Goals / Non-Goals

- Goals: record the measured provider configuration, and add a pure kit mapping from a Zitadel
  Actions v2 token payload to the claim response Zitadel appends.
- Non-Goals: deploying Zitadel or configuration as code; a webhook service; verifying the
  Zitadel signature; per-organization rollout; human login; the DolphinDB OAuth 2.0 bridge.

## Decisions

- **Organization per team is set by the user's organization.** A machine user created in the
  team-a Organization with the `x-zitadel-orgid` header received `urn:zitadel:iam:user:resourceowner:id`
  equal to that Organization's id in its id token, JWT access token and userinfo when the scope
  `urn:zitadel:iam:user:resourceowner` was requested. The team claim needs no Action.
- **Metadata keys equal the claim names.** Zitadel accepted metadata keys containing colons and
  the Actions observed the values as plain strings (v1) and base64-encoded strings (v2).
- **Actions v2 webhook is the chosen path.** Actions v1 worked with an embedded script whose
  function name equals the action name and runs for the user's own Organization, but is
  deprecated and sunset in ZITADEL V5. Actions v2 uses a `rest_call` target, an execution on the
  `preaccesstoken` and `preuserinfo` functions, and an `append_claims` response; it is
  instance-level. A local target needs the instance HTTP client deny list relaxed.
- **The kit owns only the payload-to-response mapping.** `action_claims_response` reads
  `user_metadata` entries whose keys equal the contract's kind, actor and on-behalf-of claims,
  base64-decodes each value, refuses duplicate or invalid entries, and returns `append_claims`
  in contract order. The webhook service, signature check and provider configuration stay
  deployment work.

## Risks / Trade-offs

- The webhook is a new service to run for sign-in; its failure with `interruptOnError` off
  leaves claims out and the claim mapper then refuses the token.
- Actions v2 executions are instance-level, so every team Organization shares one target.
- Human user login and signature verification were not exercised by the probe.

## Verification

- Unit tests for `action_claims_response`.
- `openspec validate --all --strict --json`, Ruff and the governance tests.
- The probe evidence holds `probe-results.json`, the probe script, the webhook script and the
  captured requests.
