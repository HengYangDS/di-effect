# Design: Identity, Policy List, Gateway and Audit Record

## Context

DR-0051 (2026-11-15) made the kit a describer of data: the access rule and decision left the
product and OpenMetadata owns visibility of the data map. DR-0059's identity and governance section
(2026-12-18) gives the data platform a different boundary: one OIDC identity with four principal
kinds, a declarative policy list compiled to native grants with no runtime general-purpose decision
point, a query gateway with request identity and purpose, a controlled writer as the only catalog
writer, and a minimal append-only audit event. This Change lands the kit-owned part of that step:
the declarations, the two minimal boundaries, the audit record and the OpenMetadata rule refusal.
It does not add an identity provider client, a token exchange or an audit sink.

## Goals / Non-Goals

- Goals: principals and the policy list compiler projected to every native owner with no drift;
  a gateway that shows only allowed tables and refuses direct bucket reads; a prefix-only
  controlled writer; a closed audit record carrying subject, actor, purpose, policy version, read
  mode and the pin vector with filters; OpenMetadata attributes cross and rules are refused; DR-0051
  updated and the guide edited.
- Non-Goals: a runtime policy decision point, row or column filtering and masking inside the
  gateway, an identity provider client or token exchange, grant deployment to real Kubernetes or
  catalog roles, an append-only audit store, and OpenMetadata configuration.

## Decisions

- **One policy list, seven owners.** `PolicyList` holds `PolicyRule` records in `declaration.py`;
  `compile_grants` emits one `Grant` per rule, action and owner for `catalog`, `storage`,
  `kubernetes`, `openmetadata`, `orchestrator`, `gateway` and `audit`. The projector is pure, so
  a test can assert the grant signatures equal the policy list for every owner.
- **Condition keys are closed.** `purpose`, `environment`, `region`, `classification`, `licence`
  and `expires_at`; an unknown key is refused rather than silently ignored and conditions are
  read-only after construction. The minimal gateway reads `purpose` and `expires_at`; the other
  conditions belong to the native owners the list compiles to.
- **The gateway is minimal and fail-closed.** `AgentReadGateway.visible_tables` returns candidates
  only when a rule matches the principal (or `*`), allows `read` or `discover`, admits the purpose
  and is not expired. `read` requires a rule granting `read` (a `discover`-only rule does not admit
  a read), accepts only `final`, `provisional`, `as_of`, `pinned` or `audit`, refuses a direct
  bucket URI before any other check, and returns the policy version it applied.
- **The controlled writer is a service account under one prefix.** `ControlledWriter.admit_write`
  refuses any principal that is not a `service_account` with the writer's subject and any target
  outside `prefix` (`prefix` itself or `prefix/...`), so a sibling prefix such as `curated/bars_v2`
  is refused. A trailing slash on the prefix is dropped, and a target with an empty, `.` or `..`
  segment is refused before the prefix comparison.
- **The audit record is closed.** `AuditEvent` is an attrs frozen class with an explicit field
  list and no `details` mapping; raw row values cannot enter it. `PinRef(catalog, snapshot_id)`
  is the pin vector entry; pins are unique and stored in canonical sorted order.
  `find_audit_records` matches every given stripped filter and the whole pin vector as a set when
  one is given.
- **OpenMetadata keeps attributes, not rules.** `build_openmetadata_table_request` refuses the
  metadata keys `rules`, `rule`, `policy`, `policies`, `conditions` and `obligations`, matched
  case-insensitively; owners, tags, tier and domain still cross.
- **DR-0066 updates DR-0051, not replaces it.** Only item 1 is replaced for the data platform;
  OpenMetadata visibility, attributes-not-rules, redaction and the data-map snapshot stand.

## Risks / Trade-offs

- The gateway checks table visibility and purpose only; row filters and masking stay in the
  engines the policy list compiles to. A deployment that expects the kit to filter rows would
  over-trust it.
- `compile_grants` emits the same grant content per owner; how each owner translates a grant
  (role names, prefix policy syntax, RBAC) is deployment work and is not tested here.
- The `purpose` condition comparison is exact and case-sensitive; a caller must pass the declared
  purpose text.
