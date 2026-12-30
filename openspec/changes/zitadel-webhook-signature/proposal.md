# Proposal: Zitadel Actions v2 Webhook Signature Verification

## Why

DR-0088 made a Zitadel Actions v2 webhook copy the `urn:di-effect:*` user metadata into tokens as
claims and left the `ZITADEL-Signature` check to the webhook service. Without that check a webhook
that accepts any POST lets any caller mint claims for any user. The owner's order of 2026-12-31
continues deployment hardening with webhook signatures. A local Zitadel v4.23.2 probe measured the
header and verified its HMAC.

## What Changes

- Add `di_effect_governance.identity.zitadel_actions.verify_action_signature` and its
  `ActionSignatureError`: given the raw request body, the signature header, the target signing
  key and the current time, it accepts a header whose `v1` hex equals HMAC-SHA256 over `t.` plus
  the raw body within the tolerance and refuses a missing, malformed, stale or mismatched header.
- Record the measured header, format and verification in DR-0103; DR-0088 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: a Zitadel Actions v2 webhook call is verified against its signature header
  before its payload is mapped.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/identity/zitadel_actions.py`.
- `tests/unit/di_effect_governance/test_zitadel_actions.py`.
- `docs/decisions/dr-0103-zitadel-webhook-signature.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0088-zitadel-organizations-and-claims.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/zitadel-webhook-signature/` (this change).
- Out of scope: the webhook HTTP service, JWT and JWE payload types, signing-key rotation, and
  owner configuration as code.
