# Proposal: OIDC Token Verification at the Gateway Edge

## Why

DR-0087 put the claim mapper in the kit and left token signature verification to the gateway
edge, which had no check to call. The owner chose token verification as the next item: verify
signature, issuer, audience and expiry against Zitadel's JWKS, then map verified claims with
the kit's mapper. A local Zitadel v4.23.2 probe measured the discovery, JWKS and access token
shape and verified a token with PyJWT 2.15.1.

## What Changes

- Add `di_effect_governance.identity.token_verification.TokenVerifier` and its
  `TokenVerificationError`: verify an OIDC JWT access token against the provider JWKS by `kid`
  and allowed algorithm, check issuer, audience, expiry and required claims, and map the
  verified claims to one principal.
- Add the `oidc` extra (`pyjwt[crypto]`) of `di-effect-governance`, its package catalog record,
  its governance integration record and its place in `all`.
- Add DR-0091 recording the measured facts and the decision; DR-0087 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: OIDC access tokens verify against the provider JWKS before the kit maps
  their claims to a principal.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/identity/token_verification.py`
  (new), `tests/unit/di_effect_governance/test_token_verification.py` (new).
- `packages/di-effect-governance/pyproject.toml`, `packages/di-effect-governance/README.md`,
  `pyproject.toml`, `uv.lock`, the optional catalog of `di-effect-core` and the governance
  integration registry.
- `docs/decisions/dr-0091-oidc-token-verification.md` (new),
  `docs/decisions/dr-0087-zitadel-oidc-multi-team.md`, `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`.
- Out of scope: a gateway service or WSGI edge; discovery and JWKS fetching, caching and
  rotation while tokens are in flight; algorithms other than RS256; token introspection.
