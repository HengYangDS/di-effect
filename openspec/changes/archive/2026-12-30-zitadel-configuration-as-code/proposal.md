# Proposal: Zitadel Configuration as Code

## Why

DR-0088, DR-0091, DR-0103 and DR-0104 measured the Zitadel provider side by hand: a team
Organization, a project with an OIDC app, an Actions v2 target and its execution. DR-0088 left
provider configuration as code to deployment work, and the owner's order of 2026-12-31 includes
Zitadel configuration as code. A local Zitadel v4.23.2 probe measured the create, repeat and
search behaviour of those APIs.

## What Changes

- Add `di_effect_governance.policy.zitadel_configuration.apply_zitadel_configuration`: given an
  HTTP client and a declaration of organizations, a project, an OIDC app, an Actions v2 target
  and an execution, it searches each named resource by name and creates it only when missing,
  sets the execution on every run, refuses an invalid declaration before any request and
  raises `RuntimeError` on an unexpected answer.
- Record the measured behaviour in DR-0106; DR-0088 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: a Zitadel configuration declaration is applied idempotently through the
  Management and Actions v2 APIs.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/zitadel_configuration.py`
  (new).
- `tests/unit/di_effect_governance/test_zitadel_configuration.py` (new).
- `docs/decisions/dr-0106-zitadel-configuration-as-code.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0088-zitadel-organizations-and-claims.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/zitadel-configuration-as-code/` (this change).
- Out of scope: updating an existing resource's fields, deleting resources, users and metadata,
  human login clients, connection and token handling.
