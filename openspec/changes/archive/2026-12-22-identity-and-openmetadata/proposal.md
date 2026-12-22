# Proposal: Identity, Policy List, Gateway and Audit Record

## Why

DR-0059's Change sequence makes "Identity and OpenMetadata" the step parallel with orchestration
and resource projection: the policy list in Git, the four principal kinds of one OIDC identity,
the controlled writer with a prefix write, the audit schema, the OpenMetadata projection and a
minimal agent read gateway, with DR-0051 and the governance guide edited. Its acceptance is that a
reader sees only allowed tables, a direct bucket read is refused, an over-reaching write is
refused, and the audit record holds subject, actor, purpose, policy version, read mode and the pin
vector. The governance package today has redaction, a legacy audit payload and the OpenMetadata
table request, but no principals, no policy list, no gateway, no controlled writer, no closed
audit record and no rule refusal in the OpenMetadata projection.

## What Changes

- Add `di_effect_governance.identity.principals`: the `Principal` kinds (`person`, `workload_run`,
  `service_account`, `agent`) and `agent_principal`; an agent carries its subject and actor.
- Add `di_effect_governance.policy.declaration`: `PolicyRule`, `PolicyList`, `Grant`,
  `NativeGrants` and `compile_grants`, projecting the declarative list once to each of the seven
  native owners.
- Add `di_effect_governance.policy.gateway`: `AgentReadGateway`, `GatewayRead`, `ControlledWriter`,
  `AccessDeniedError` and `refuse_direct_bucket_read`; the gateway admits only allowed tables and
  purposes and refuses direct bucket reads; the controlled writer admits only its service account
  under its prefix.
- Extend `di_effect_governance.policy.audit` with the closed `AuditEvent`, `PinRef`,
  `build_audit_record` and `find_audit_records`; the legacy `build_audit_event` stays.
- Refuse policy rule metadata keys in `build_openmetadata_table_request`; attributes still cross.
- Add DR-0066, mark DR-0051 item 1 as replaced for the data platform, update the decision index
  and the governance guide.
- Add the `data-platform` and `catalog-lineage` spec deltas.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds principals and the policy list compiler, the agent read gateway, the
  controlled writer and the audit record.
- `catalog-lineage`: the OpenMetadata table request refuses policy rules.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/` (`identity/principals.py`,
  `policy/declaration.py`, `policy/gateway.py`, `policy/audit.py`, `catalog/openmetadata.py`).
- `docs/decisions/dr-0066-policy-list-gateway-and-controlled-writer.md` (new),
  `dr-0051-...md` and `docs/decisions/README.md`, `docs/guides/data-platform/governance-observability.md`.
- Out of scope: token exchange with an identity provider, an audit sink, Kubernetes and catalog
  grant deployment, and enforcement inside the engines that serve data.
