# Proposal: Kubernetes Team Provisioning

## Why

DR-0095 projects a policy list's teams to native owner declarations, including one Kubernetes
Namespace manifest per team (`kubernetes_namespaces`). The projection calls no native API, so
a deployment still creates the namespaces by hand. DR-0100 and DR-0101 applied the DolphinDB
and OpenMetadata declarations through their APIs; the owner's order of 2026-12-30 continues the
same work for Kubernetes.

## What Changes

- Add `di_effect_governance.policy.kubernetes_provisioning.apply_kubernetes_namespaces`: given
  a kubectl runner and the projected Namespace manifests, it applies each manifest and reports
  the created, configured and unchanged namespaces, and refuses a manifest outside its safe
  set before applying any.
- Record the measured Kubernetes behaviour on OrbStack in DR-0102; DR-0095 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the projected Kubernetes Namespace manifests are applied through the
  Kubernetes API idempotently.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/kubernetes_provisioning.py`
  (new).
- `tests/unit/di_effect_governance/test_kubernetes_provisioning.py` (new).
- `docs/decisions/dr-0102-kubernetes-team-provisioning.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0095-native-owner-team-grants.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/kubernetes-team-provisioning/` (this change).
- Out of scope: deleting namespaces no longer declared; Kubernetes RBAC, service accounts and
  role bindings; a Kubernetes client dependency.
