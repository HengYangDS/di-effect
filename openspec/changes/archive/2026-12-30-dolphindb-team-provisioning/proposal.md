# Proposal: DolphinDB Team Provisioning

## Why

DR-0095 projects a policy list's teams to native owner declarations, including one DolphinDB
group per team with its mapped `TABLE_READ` and `TABLE_WRITE` privileges. The projection calls
no native API, so a deployment still creates the groups and grants by hand. The owner's order
of 2026-12-30 puts native API application third; DolphinDB comes first because a 3.00.6
container runs on this host and its grant API is measured (DR-0075).

## What Changes

- Add `di_effect_governance.policy.native_provisioning.apply_dolphindb_groups`: given a script
  runner and the projected `DolphinDBGroup` declarations, it creates the missing groups,
  re-issues each mapped privilege grant, reports existing groups and unmapped actions, and
  refuses names, resources or privileges outside its safe set.
- Record the measured DolphinDB 3.00.6 provisioning behaviour in DR-0100; DR-0095 is updated in
  part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the projected DolphinDB groups and grants are applied through the
  DolphinDB API idempotently.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/native_provisioning.py` (new).
- `tests/unit/di_effect_governance/test_native_provisioning.py` (new).
- `docs/decisions/dr-0100-dolphindb-team-provisioning.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0095-native-owner-team-grants.md`, `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/dolphindb-team-provisioning/` (this change).
- Out of scope: removing grants or groups no longer declared; Kubernetes namespaces and
  OpenMetadata teams; user and group membership; a connection or CLI of its own.
