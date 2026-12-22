# Tasks

## 1. Principals and the policy list

- [x] 1.1 Model the four principal kinds. Done when `identity/principals.py` holds `Principal` and
      `agent_principal`, an agent carries distinct subject and actor, and invalid fields are
      refused.
- [x] 1.2 Declare the policy list and compile it. Done when `policy/declaration.py` holds
      `PolicyRule`, `PolicyList`, `Grant`, `NativeGrants` and `compile_grants`, and every one of
      the seven native owners receives the same grants as the list.

## 2. Gateway and controlled writer

- [x] 2.1 Add the minimal agent read gateway. Done when `policy/gateway.py` holds
      `AgentReadGateway`, `GatewayRead`, `AccessDeniedError` and `refuse_direct_bucket_read`, a reader
      sees only allowed tables, and a direct bucket read is refused.
- [x] 2.2 Add the controlled writer. Done when `ControlledWriter.admit_write` admits only the
      writer's service account under its prefix and refuses a write outside the prefix or from
      another principal.

## 3. Audit record and OpenMetadata

- [x] 3.1 Add the closed audit record and filters. Done when `policy/audit.py` holds `AuditEvent`,
      `PinRef`, `build_audit_record` and `find_audit_records`, the record carries subject, actor,
      purpose, policy version, read mode and the pin vector, has no open payload, and filters
      find it by each field.
- [x] 3.2 Refuse policy rules in the OpenMetadata projection. Done when
      `build_openmetadata_table_request` carries attributes and refuses rule metadata keys.

## 4. Decision, guide and specification

- [x] 4.1 Record DR-0066 and update DR-0051. Done when DR-0066 updates DR-0051 item 1, the index
      lists it, and the governance guide describes the policy list, principals, gateway,
      controlled writer, audit record and rule refusal.
- [x] 4.2 Add the `data-platform` and `catalog-lineage` deltas. Done when their scenarios name
      the tests that falsify them and `openspec validate --all --strict --json` passes.
