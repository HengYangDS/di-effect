---
subject: di-effect:decision:policy-list-gateway-and-controlled-writer
role: decision
state: canonical
decision_id: DR-0066
decision_status: accepted
date: 2026-12-22
relations:
  current_owner:
    - ../../packages/di-effect-governance/src/di_effect_governance/policy/declaration.py
    - ../../packages/di-effect-governance/src/di_effect_governance/policy/gateway.py
    - ../../packages/di-effect-governance/src/di_effect_governance/policy/audit.py
    - ../../packages/di-effect-governance/src/di_effect_governance/identity/principals.py
  updates: DR-0051
  updated_by: [DR-0098]
---

# DR-0066: Policy List, Minimal Gateway, Controlled Writer and the Audit Record

## Context

DR-0051 (2026-11-15) decided that the kit describes data and does not enforce access: the access
rule and decision left the product, OpenMetadata owns visibility of the data map, and the kit keeps
redaction and an audit builder. DR-0059's identity and governance section, accepted on
2026-12-18, states a different boundary for the data platform: one OIDC identity with four
principal kinds, a declarative policy list in Git compiled to each native owner's grants and no
runtime general-purpose decision point, a query gateway with request identity and purpose, a
controlled writer as the only catalog writer, and a minimal append-only audit event. The Change
sequence then puts "Identity and OpenMetadata" as step 6 and asks for the policy list, principals,
controlled writer, audit schema and confluence, prefix write, OpenMetadata projection, minimal
agent read gateway, and DR-0051 and guide edits.

## Decision

DR-0051 is updated as follows; all other items of DR-0051 stand.

1. DR-0051 item 1 ("The kit is not an enforcement point") is replaced for the data platform, and
   so are item 6 (the audit builder records no access decision) and item 8 (the kit keeps no
   record of views and is not in the read path), as marked in DR-0051. The
   kit now owns a declarative policy list (`policy/declaration.py`: subject, action, resource,
   conditions and obligations) and compiles it once to each native owner's grant list: catalog,
   storage, kubernetes, openmetadata, orchestrator, gateway and audit. No runtime general-purpose
   policy decision point is introduced.
2. The kit adds two minimal enforcement points over that policy list. `AgentReadGateway` answers
   which tables a principal may discover or read for a stated purpose, admits a read of an allowed
   table with its read mode, and refuses a direct bucket read. `ControlledWriter` admits a write
   only from the writer's service account under its declared prefix. An over-reaching write is
   refused.
3. The four principal kinds of one OIDC identity are modelled in `identity/principals.py`: person,
   workload run, service account and agent. An agent carries its subject and actor, and never
   takes a person's identity as its own.
4. The audit record is a closed record (`AuditEvent` in `policy/audit.py`) carrying subject, actor,
   purpose, policy version, read mode and the input pin vector, plus the other minimal identity,
   binding and decision fields of DR-0059. It has a fixed field set and no free-form payload, so
   raw row values cannot enter it.
5. OpenMetadata keeps authority for data-map visibility (DR-0051 item 2) and attributes cross
   while rules do not (DR-0051 item 4). The table request refuses policy rule metadata.
6. Redaction, the data-map snapshot and the legacy `build_audit_event` payload stay as they are
   (DR-0051 items 5 and 7).

## Alternatives Rejected

- **A runtime policy decision point.** The policy list compiles to native grants and the two
  kit-owned boundaries are small, so a general evaluator would add a second answer without an
  enforcement point that needs it.
- **Enforcing row and column masking inside the gateway.** The gateway is minimal: table
  visibility, purpose, read mode and refusal of a direct path. Masking stays a redaction utility
  of the caller; rule-level row filters stay in the engine that serves the data.
- **Projecting policy rules into OpenMetadata.** Metadata is visibility only (DR-0051 item 4);
  rules in the catalog would be a rule copy with no enforcement power.
- **Allowing reads directly from object storage.** A direct path bypasses the gateway's purpose
  and policy-version record; the gateway refuses it.
- **A free-form audit `details` mapping.** It would let raw values into the audit store; the
  closed record refuses unknown fields.

## Consequences and Boundary

- What changes: DR-0051 items 1, 6 and 8 are replaced for the data platform; the kit gains a policy list
  compiler, the four principal kinds, the gateway and controlled writer boundaries, the closed
  audit record and its filters, and the OpenMetadata rule-key refusal; the governance guide states
  these boundaries.
- What stays: OpenMetadata's own roles decide data-map visibility; the kit configures no
  OpenMetadata instance; redaction is not access control; no token exchange or identity provider
  client is added; no audit sink is built (the record is built and filtered only).
- A deployment must compile the policy list to each native owner's grants; the tests prove the
  projected grants equal the policy list for every owner.

## Evidence and Revisit

- Code: `packages/di-effect-governance/src/di_effect_governance/policy/declaration.py`,
  `policy/gateway.py`, `policy/audit.py`, `identity/principals.py`, `catalog/openmetadata.py`.
- Tests: `tests/unit/di_effect_governance/test_policy_declaration.py`, `test_read_gateway.py`,
  `test_audit_records.py`, `test_principals.py`, `test_openmetadata_projection.py`.

Both enforcement points record their decisions in the closed record: the read gateway by
[DR-0097](dr-0097-gateway-read-audit.md) and the controlled writer by
[DR-0098](dr-0098-writer-audit.md), which also makes the record's read mode a read-only field
and gives the writer declaration its purpose and policy version. (Added to by DR-0098.)

- Revisit if a policy decision point is needed for an enforcement point the kit does not own, if
  an identity provider client or token exchange is added, or if a row or column filter is moved
  into the kit's gateway.
