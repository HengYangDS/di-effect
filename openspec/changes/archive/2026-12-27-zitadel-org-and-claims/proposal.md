# Proposal: Zitadel Organizations, User Metadata and Actions v2 Claim Mapping

## Why

DR-0087 recorded Zitadel as the first-phase OIDC provider and left the provider-side
configuration unmeasured: the `urn:di-effect:*` claims needed Zitadel Actions or metadata. The
owner asked to continue the next phase of multi-team isolation with the Zitadel side first. A
local Zitadel v4.23.2 probe measured Organizations per team, the resourceowner team claim, user
metadata keys and both Actions versions.

## What Changes

- Add DR-0088 recording the probe: one Zitadel Organization per team, the team claim from scope
  `urn:zitadel:iam:user:resourceowner`, user metadata keys named like the claims, Actions v2
  `rest_call` webhook returning `append_claims`, base64 metadata values, the local target deny
  list, and Actions v1 sunset in V5; DR-0087 is updated in part.
- Add `di_effect_governance.identity.zitadel_actions.action_claims_response`: a pure mapping from
  a Zitadel Actions v2 token-function payload to the `append_claims` response, using the same
  `ClaimContract` names as `identity.claims`.
- Update the data-platform spec and the governance guide with the Zitadel configuration and the
  mapper.
- Probe evidence stays in the ignored local evidence directory.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: a Zitadel Actions v2 payload maps to claim responses for the claim names of
  the contract.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/identity/zitadel_actions.py` (new),
  `tests/unit/di_effect_governance/test_zitadel_actions.py` (new).
- `docs/decisions/dr-0088-zitadel-organizations-and-claims.md` (new),
  `docs/decisions/dr-0087-zitadel-oidc-multi-team.md`, `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`.
- Out of scope: deploying Zitadel, a webhook service, signature verification, per-organization
  rollout, human login, and the DolphinDB OAuth 2.0 bridge.
