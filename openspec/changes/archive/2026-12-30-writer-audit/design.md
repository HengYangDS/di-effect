# Design: Writer Audit

## Context

`ControlledWriter` in `di_effect_governance.policy.gateway` is the kit's write enforcement
point: it admits a write only from its declared service account under the declared prefix and
refuses everything else (DR-0066). It carries `catalog`, `prefix` and `service_account` and no
record of its decisions. `AuditEvent` and `AuditLog` in `policy.audit` build, filter and keep
the closed record; DR-0097 made `AgentReadGateway` record one record per read decision.
`AuditEvent` requires `read_mode` among `READ_MODES`, a field that describes a read.

## Goals / Non-Goals

- Goals: one closed audit record per write decision at the writer; a record schema that fits
  both reads and writes; shared record building; tests; a decision record; the spec delta and
  guide text.
- Non-Goals: an external audit sink; auditing malformed write requests; the writer's native
  privileges; several writers per catalog; changing the prefix or service-account rule.

## Decisions

- **Read mode belongs to a read.** `AuditEvent.read_mode` becomes optional; a value present
  must be one of `READ_MODES`, and a record whose normalized action is `read` must carry one.
  A write record carries none. `find_audit_records` keeps matching an absent mode only when no
  mode filter is given.
- **The writer declaration carries purpose and policy version.** A write request has no
  purpose field of its own and the writer is not derived from a policy list at runtime, so
  `ControlledWriter(catalog, prefix, service_account, purpose, policy_version, audit=None)`
  states, in one place, who may write where, why, and under which policy version. A blank
  purpose or version is refused.
- **One record per write decision.** Allow: `decision` `allow`, `action` `write`,
  `resource_type` `catalog`, `dataset_id` the writer's catalog, `physical_binding` the
  normalized target, the declaration's purpose and policy version, and the principal's
  subject, team, actor, acting-on-behalf-of and auth method. Deny from another principal:
  reason code `not_writer_account`; deny outside the prefix: `outside_prefix`. `input_pins` is
  empty and no read mode is recorded.
- **Malformed targets record nothing.** `admit_write` normalizes the target first; a
  `ValueError` (empty, `.` or `..` segment) is a refused request, not a decision.
- **Shared building.** One private `_record_decision` helper in `policy.gateway` builds and
  appends the record for both the gateway and the writer; a failed log append raises and the
  write is not admitted, as on the read path.
- **Unchanged surfaces.** The prefix and service-account rule, the `AccessDeniedError` and
  `ValueError` behaviour and the returned path keep their contract; only the declaration gains
  two required fields and the optional log.

## Survey

`tool-survey "controlled writer audit record for di-effect governance"` ran on 2026-12-30 before
this change: no installed Skill, library entry or CLI covers the kit's closed audit record; the
kit's own `AuditEvent`, `AuditLog` and `find_audit_records` are the existing owner and are
extended here.

## Risks / Trade-offs

- `ControlledWriter`'s constructor gains two required fields; every construction must state its
  purpose and policy version. The kit has one consumer here (its tests and guide), both updated.
- A write record drops read mode; a reader of the audit log must treat the absent field as
  "not a read", not as missing data.
- A failed log write stops writer traffic, the same fail-closed choice as the read path.

## Migration Plan

Update the two test constructions and the guide sentence for the writer's declaration; no data
or configuration migrates.
