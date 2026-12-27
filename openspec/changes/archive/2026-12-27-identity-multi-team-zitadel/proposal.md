# Proposal: Zitadel OIDC Provider and First-Phase Multi-Team Isolation

## Why

DR-0082 records the owner's answer of 2026-12-26: a new OIDC provider serves the four principal
kinds, multi-team isolation is required in the first phase, and sensitive data stays out of it.
DR-0066 built the policy list, gateway, controlled writer and audit record without a provider
client or a team model. DR-0065 measured that DolphinDB 3.00.6 offers OAuth 2.0 single sign-on
and not OpenID Connect, so the server needs an OAuth 2.0 userinfo endpoint or a bridge outside it.
On 2026-12-27 the owner chose Zitadel as the self-hosted OIDC provider. This Change adds the
kit-owned part of that first phase and records the provider decision.

## What Changes

- Add DR-0087 recording Zitadel as the first-phase OIDC provider, the Organization-per-team model,
  the AGPL boundary (an unmodified separate service, with its MIT and Apache-2.0 exceptions) and
  the DolphinDB OAuth 2.0 bridge status; DR-0082 is updated in part.
- `di_effect_governance.identity.principals`: `Principal` gains a required `team`; a principal
  belongs to exactly one team.
- Add `di_effect_governance.identity.claims`: a pure mapping from verified OIDC claims to one
  `Principal` with its team, refusing a missing or unknown kind, a missing team and an invalid
  agent actor; signature, issuer, audience and expiry verification stay at the edge.
- `di_effect_governance.policy.declaration`: `PolicyRule` gains a required `team`; `Grant` gains
  `team`; `compile_grants` carries it to every native owner.
- `di_effect_governance.policy.gateway`: a rule admits only principals of its own team; the
  gateway lists and admits only tables allowed to the principal's team.
- `di_effect_governance.policy.audit`: `AuditEvent` gains `team` and a team filter.
- Update the data-platform spec and the governance guide.
- Probe DolphinDB 3.00.6 `oauthLogin` against a local Zitadel instance and record whether the
  server can use Zitadel's userinfo endpoint directly or needs a bridge.
- **Breaking:** `Principal`, `PolicyRule`, `Grant` and `AuditEvent` gain required fields. No
  package outside this workspace consumes them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: a principal and a policy rule carry one team; verified OIDC claims map to one
  principal and one team; the gateway, grants and audit record are team-scoped.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/identity/principals.py`,
  `identity/claims.py` (new), `policy/declaration.py`, `policy/gateway.py`, `policy/audit.py`.
- `tests/unit/di_effect_governance/` (principals, policy declaration, gateway, audit records,
  claims).
- `docs/decisions/dr-0087-...md`, `dr-0082-dolphindb-owner-answers.md`, `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/identity-multi-team-zitadel/` (proposal, design, spec delta, tasks).
- Probe evidence under the ignored local evidence directory.
- Out of scope: running Zitadel as a production service; Zitadel configuration as code; grant
  deployment to DolphinDB, OpenMetadata, Kubernetes or the gateway's edge; row and column
  filtering; sensitive data; the bridge implementation unless the probe shows it is needed;
  OpenMetadata's and DolphinDB's own sign-in configuration.
