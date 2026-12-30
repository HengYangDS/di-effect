---
subject: di-effect:decision:writer-audit
role: decision
state: canonical
decision_id: DR-0098
decision_status: accepted
date: 2026-12-30
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: [DR-0066, DR-0097]
---

# DR-0098: The Controlled Writer Records Each Write Decision in the Closed Audit Record

## Context

DR-0066 named two minimal enforcement points over the policy list, `AgentReadGateway` and
`ControlledWriter`, and the closed `AuditEvent` record. DR-0097 made the gateway record every
read decision. The writer still decided without a record: an admitted write, a write from
another principal and a write outside the declared prefix left no trace of who wrote what,
under which purpose or policy version. The record itself was read-shaped: `read_mode` was
required and had to be one of `READ_MODES`, so a write decision could not enter it. On
2026-12-30 the owner chose the writer audit as the next block of the multi-team work, after the
read audit.

## Decision

**`ControlledWriter.admit_write` records one closed `AuditEvent` per write decision in the
`AuditLog` it is given, and the record's read mode belongs to a read.**

- **Read mode belongs to a read record.** `AuditEvent.read_mode` is optional; a value present
  must be one of `READ_MODES`, a record whose normalized action is `read` must carry one, and a
  record of any other action carries none. `build_audit_record` takes `read_mode=None` by
  default, and `find_audit_records` matches an absent mode only when no mode filter is given.
- **The writer declaration carries purpose and policy version.**
  `ControlledWriter(catalog, prefix, service_account, purpose, policy_version, audit=None)`:
  a write request has no purpose field of its own and the writer is not derived from a policy
  list at runtime, so the declaration states in one place who may write where, for which
  purpose and under which policy version. A blank purpose or version is refused.
- **One record per write decision.** Allow: `decision` `allow`, `action` `write`,
  `resource_type` `catalog`, `dataset_id` the writer's catalog, `physical_binding` the
  normalized target, the declaration's purpose and policy version, the principal's subject,
  team, actor, acting-on-behalf-of and auth method, an empty pin vector and no read mode. Deny
  from another principal: reason code `not_writer_account`; deny outside the prefix:
  `outside_prefix`. No matched rule is recorded.
- **Malformed target records nothing.** The target is normalized first; an empty, `.` or `..`
  segment raises `ValueError` as a refused request, not a decision.
- **Shared building and the fail-closed rule.** One private `_record_decision` in
  `policy.gateway` builds and appends the record for the gateway and the writer. A failed
  append raises and the write is not admitted, as on the read path; on a refused write that
  means the log's error (such as `OSError`) reaches the caller instead of `AccessDeniedError`,
  and no record and no admission result.
- **Unchanged surfaces.** The prefix and service-account rule and the returned path keep their
  contract; the exception on a deny is `AccessDeniedError` unless its audit record cannot be
  appended, which is the fail-closed rule above.

## Alternatives Rejected

- **Keep `read_mode` required and name a mode for a write.** No read mode describes a write;
  any value would put a false field into the audit record.
- **Take purpose and policy version from the principal.** The principal carries neither; a
  purpose taken from the subject's kind would be invented.
- **Require a purpose on every `admit_write` call.** The declaration writes for one purpose;
  a per-call argument would let the same writer audit different purposes without any rule
  checking them.
- **Record only admitted writes.** A refused write is the security-relevant case; both sides of
  a decision are recorded, as on the read path.
- **A second audit schema for writes.** One closed record with an action field and an optional
  read mode keeps the platform's audit store and filters single.

## Consequences and Boundary

DR-0066 and DR-0097 are updated in part: both list DR-0098 under `relations.updated_by`, and
the passage DR-0098 adds under Evidence and Revisit carries "(Added to by DR-0098.)" with its
link; the rest of both records stays in force. The Change `writer-audit` adds the read-mode
rule, the writer's declaration fields and recording, its tests, the data-platform requirements
and the guide text. Out of scope and unproved: an external audit sink or a durable store beyond
the JSON-lines file; auditing malformed write requests; the writer's native catalog or storage
privileges; several writers per catalog; write decisions of any path other than
`ControlledWriter`.

## Evidence and Revisit

Read on 2026-12-30 from the unit tests in
`tests/unit/di_effect_governance/test_writer_audit.py` and `test_audit_records.py`: an admitted
write leaves one `allow` record with the declaration's purpose and policy version, the
catalog, the target, no read mode and an empty pin vector, found by `team`, `purpose` and
`policy_version` filters and never by a read-mode filter; an agent principal and an
outside-prefix target leave `deny` records with reason codes `not_writer_account` and
`outside_prefix` and the principal's team; a target with a `..` or an empty segment raises
`ValueError` and records nothing; a log whose file cannot be opened refuses the write with
`OSError`; a read record without a read mode and a read record with an invalid mode are
refused, while a write record without a mode is accepted and its payload carries null. Facts
read: `policy/gateway.py` (`ControlledWriter`, `AgentReadGateway`), `policy/audit.py`
(`AuditEvent`, `build_audit_record`, `find_audit_records`), `tests/unit/di_effect_governance/test_read_gateway.py`,
and DR-0066 and DR-0097.

Revisit when an external audit sink or a durable audit store is built; when a write request
carries its own purpose; when a second writer path is added; or when the writer is derived from
a policy list and its version can come from there.
