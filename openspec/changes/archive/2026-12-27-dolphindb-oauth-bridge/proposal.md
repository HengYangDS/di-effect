# Proposal: DolphinDB OAuth 2.0 Bridge

## Why

DR-0087 recorded that DolphinDB 3.00.6 client-credentials `oauthLogin` sends no scope and
Zitadel refuses the token request for the missing scope, so the path needs a thin OAuth 2.0
bridge. A local probe measured DolphinDB's exact requests: a form POST with client credentials
and no scope, then a bearer GET to userinfo. The owner chose the DolphinDB bridge as the next
item.

## What Changes

- Add `di_effect_governance.identity.dolphindb_oauth_bridge.DolphinDBOAuthBridge`: a WSGI app
  whose `/token` adds the scope to DolphinDB's token request and forwards it, and whose
  `/userinfo` forwards the bearer token to the identity provider's userinfo endpoint.
- Add DR-0089 recording the measured requests and the bridge; DR-0087 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: a DolphinDB OAuth 2.0 bridge adds the configured scope and forwards the
  token and userinfo calls.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/identity/dolphindb_oauth_bridge.py`
  (new), `tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py` (new).
- `docs/decisions/dr-0089-dolphindb-oauth-bridge.md` (new),
  `docs/decisions/dr-0087-zitadel-oidc-multi-team.md`, `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`.
- Out of scope: a production runner (container or service manager), DolphinDB's
  authorization-code web login through the bridge, sensitive data and grant provisioning.
