# Proposal: OpenMetadata Team Provisioning

## Why

DR-0095 projects a policy list's teams to native owner declarations, including one OpenMetadata
create-team payload per team (`openmetadata_teams`). The projection calls no native API, so a
deployment still creates the teams by hand. DR-0100 applied the DolphinDB declarations through
its API; the owner's order of 2026-12-30 continues the same work for OpenMetadata.

## What Changes

- Add `di_effect_governance.policy.openmetadata_provisioning.apply_openmetadata_teams`: given
  an HTTP client from `openmetadata_client` and the projected team payloads, it PUTs each team
  to `/v1/teams`, reports the created and the existing teams, and refuses a payload outside its
  safe set before sending any request.
- Record the measured OpenMetadata 2.1.1 team API behaviour in DR-0101; DR-0095 is updated in
  part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the projected OpenMetadata teams are applied through the OpenMetadata REST
  API idempotently.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/openmetadata_provisioning.py`
  (new).
- `tests/unit/di_effect_governance/test_openmetadata_provisioning.py` (new).
- `docs/decisions/dr-0101-openmetadata-team-provisioning.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0095-native-owner-team-grants.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/openmetadata-team-provisioning/` (this change).
- Out of scope: removing teams no longer declared; team hierarchy, roles, policies and user
  memberships; Kubernetes namespaces through their API; a new dependency.
