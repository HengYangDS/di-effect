# Proposal: Writer Audit

## Why

DR-0097 records every read decision of `AgentReadGateway` in the closed audit record. The other
minimal enforcement point of the policy list, `ControlledWriter`, still decides a write with no
record: an admitted write, a write from another principal and a write outside the prefix leave
no trace of who wrote what, under which purpose or policy version. The audit record itself was
shaped around reads: `read_mode` is required and must be one of the read modes, so a write
decision has no way to enter it.

## What Changes

- Make `read_mode` a read-only field of `AuditEvent`: it may be absent, it must be one of
  `READ_MODES` when present, and a record whose action is `read` must carry one.
- `ControlledWriter` declares its `purpose` and `policy_version` and takes an optional
  `audit` log; `admit_write` records one closed `AuditEvent` for every decision: `allow` with
  the catalog, target and declaration fields, or `deny` with reason code
  `not_writer_account` or `outside_prefix`. A malformed target records nothing and a failed log
  write refuses the write.
- Share the record building between the gateway and the writer in one private helper.
- Add DR-0098 recording the decision; DR-0066 and DR-0097 are updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the controlled writer records each write decision in the closed audit
  record, and the record's read mode belongs to a read.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/audit.py`,
  `policy/gateway.py`.
- `tests/unit/di_effect_governance/test_writer_audit.py` (new) and updates to
  `test_audit_records.py` and `test_read_gateway.py`.
- `docs/decisions/dr-0098-writer-audit.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0066-policy-list-gateway-and-controlled-writer.md`,
  `docs/decisions/dr-0097-gateway-read-audit.md`, `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/writer-audit/` (this change).
- Out of scope: an external audit sink; auditing a malformed write request; the writer's
  native privileges (catalog or storage grants); several writers per catalog.
