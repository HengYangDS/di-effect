# Proposal: Native Owner Team Grants

## Why

First-phase multi-team isolation reaches the gateway edge: `TokenVerifier` verifies a bearer
token and `GatewayEdge` and `GatewayService` serve reads per team (DR-0091 to DR-0093). The
policy list in Git carries one team on every rule and `compile_grants` projects the same
team-scoped grants to each native owner, but only the gateway consumes them. The other owners
the first phase names — DolphinDB groups, OpenMetadata teams and Kubernetes namespaces — have
no derivation from the policy list, so a deployment transcribes the team-scoped grants into
them by hand.

## What Changes

- Add `di_effect_governance.policy.native_owners`, pure projections from a policy list to each
  native owner's team declaration: one Kubernetes Namespace per team, one OpenMetadata team per
  team and one DolphinDB group per team with the team's mapped privilege grants; the gateway
  edge keeps the policy list payload it already reads.
- Add DR-0094 recording the decision; DR-0087 and DR-0093 are updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the policy list's team-scoped grants project to the native owners' team
  declarations.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/native_owners.py` (new).
- `tests/unit/di_effect_governance/test_native_owners.py` (new).
- `docs/decisions/dr-0094-native-owner-team-grants.md` (new), `docs/decisions/README.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/native-owner-grants/` (this change).
- Out of scope: calling the native owner APIs (no provisioning client); Kubernetes RBAC roles
  and bindings; OpenMetadata roles, policies and users; a DolphinDB privilege mapping beyond
  the measured table-level read and write; Zitadel configuration as code.
