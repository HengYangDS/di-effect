# Proposal: Human Authorization Code Login

## Why

DR-0087 and DR-0088 measured Zitadel with machine users only and left human user login through
the authorization code flow unproved. DR-0091 assumed a Zitadel ID token carries only the login
client id as its audience, so a verifier configured with the project audience would refuse it.
The owner's order of 2026-12-31 continues deployment hardening with human authorization code
login. A local Zitadel v4.23.2 probe measured the flow and found that the human ID token carries
the project audience too, so the gateway verifier as built would accept an ID token as an access
token.

## What Changes

- `di_effect_governance.identity.token_verification.TokenVerifier` requires a non-empty `jti`
  claim, the RFC 9068 access token identifier that Zitadel access tokens carry and ID tokens do
  not, so an ID token that shares the issuer, signing key and audience is refused.
- Record the measured human authorization code flow in DR-0104; DR-0091 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: an OIDC access token without a `jti` claim is refused, so an ID token is not
  accepted as an access token.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/identity/token_verification.py`.
- `tests/unit/di_effect_governance/test_token_verification.py`.
- `docs/decisions/dr-0104-human-authorization-code-login.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0091-oidc-token-verification.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/human-authorization-code-login/` (this change).
- Out of scope: the login UI, the gateway webhook service, provider configuration as code,
  refresh tokens and logout.
