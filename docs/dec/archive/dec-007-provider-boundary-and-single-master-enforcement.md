---
id: DEC-007-provider-boundary-and-single-master-enforcement
kind: DEC
status: superseded
owner: architecture-committee
date: 2026-03-08
decision_version: 1.1
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Enforce provider-readiness productionization and single-master authority lock.
supersedes:
superseded_by: DEC-009
links:
---

# DEC-007: Provider Boundary and Single-Master Enforcement

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Superseded
- **Decision Date**: 2026-03-08
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Superseded By**: DEC-009
- **Scope**: Historical provider boundary enforcement | Archive
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

- Enforce stage-hard governance for `provider_readiness` and `authority_lock`.
- `provider_readiness`: provider boundary must be runtime-enforced and preflight-validated.
- `authority_lock`: single-master control-plane lock is mandatory.
- Non-master providers remain adapter endpoints only; they cannot become authoritative task truth.

---

## Context

The architecture defines a single-master provider direction, but unattended execution requires hard
stage gates to prevent dual-master drift and hidden operator state.

---

## Decision

- The master provider (as declared in the control plane lock) is the only authoritative lifecycle
  source for task state transitions.
- `WorkProvider` / `ControlPlanePort` boundary is mandatory for all task lifecycle writes.
- Non-master providers are optional and adapter-only.
- Stage checkpoints with evidence are mandatory at provider and authority boundaries.
- Stage closure is blocked on any unresolved gate failure.

---

## Alternatives Considered

- Soft governance with best-effort provider preflight (rejected — insufficient for unattended
  execution).
- Dual-master during migration with manual reconciliation (rejected — drift risk).

---

## Consequences

- Control-plane ownership is explicit and auditable.
- Human and multi-agent runs can resume from durable checkpoints.
- Migration friction increases short term due to strict gate requirements.
- Long-term operational ambiguity and coordination overhead are reduced.

---

## Rollback Plan

1. Stop stage progression immediately when single-master invariants fail.
1. Revert stage-local control-plane updates as one unit.
1. Restore from latest valid checkpoint and rerun provider-authority gates.
1. Any temporary bypass requires explicit architecture approval.

---

## Evidence

- Control plane lock: `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli`
  `work_tracking/control_plane_lock.py` ([source][ref-1])
- Control-plane coordination spec: [`openspec/specs/control-plane-coordination/spec.md`][ref-2]
- Provider boundary spec: [`openspec/specs/provider-boundaries/spec.md`][ref-3]

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                       | Impact                                                          | Evidence                                                                     |
| ------- | ---------- | ------------ | ----------------------------------------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Move superseded DEC to archive and normalize metadata | Transfers current authority to the superseding decision record. | frontmatter + [Decision Change Ledger](#decision-change-ledger)              |
| 1.0     | 2026-03-22 | Superseded   | Mark provider boundary enforcement superseded         | Transfers current authority to the superseding decision record. | frontmatter supersession + [Decision Change Ledger](#decision-change-ledger) |

[ref-1]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py
[ref-2]: ../../../openspec/specs/control-plane-coordination/spec.md
[ref-3]: ../../../openspec/specs/provider-boundaries/spec.md
