---
id: DEC-006-enterprise-agentic-control-plane
kind: DEC
status: superseded
owner: architecture-committee
date: 2026-03-08
decision_version: 1.1
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Adopt single-master work-tracking control plane with provider adapter boundary, OpenSpec governance, and Docker-first runtime.
supersedes: ''
superseded_by: DEC-009-worktree-first-local-collaboration-and-gitlab-projection
links:
  - openspec/specs/control-plane-coordination/spec.md
  - openspec/specs/provider-boundaries/spec.md
---

# DEC-006: Enterprise Agentic Control Plane

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Superseded
- **Decision Date**: 2026-03-08
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Superseded By**: DEC-009
- **Scope**: Historical control-plane model | Provider boundary | Archive
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

- This historical decision established a single-master work-tracking control plane with adapter
  boundary isolation via `ControlPlanePort`.
- At the time of acceptance, the then-current master provider followed the pre-control-plane
  authority model.
- The active collaboration model is now defined by [DEC-009][ref-6].
- Keep OpenSpec as repo-level design governance and enforce Docker-first runtime execution.
- Provider adapters (GitLab and any historical second-authority residue) are pluggable through
  `WorkProvider` boundary.

---

## Context

The project has mature governance scripts and multiple integrations. Control-plane ownership must be
explicit to support human + multi-agent collaboration and cross-dialog recoverability.

---

## Decision

- A single master provider controls task lifecycle state transitions. At the time this decision was
  accepted, that master was configured through the then-current control-plane policy and validated
  via [`control_plane_lock.py`][ref-1].
- A `WorkProvider` / `ControlPlanePort` boundary is mandatory to keep provider integrations
  replaceable.
- Non-master providers operate as mirrors or read-only adapters.
- OpenSpec documents remain mandatory for durable design and change governance.
- Docker-first runtime is mandatory for policy and release-critical workflows.
- The original target state assumed no compatibility residue after cutover acceptance; this was
  relaxed and redefined in a follow-up decision by [DEC-009][ref-7].

---

## Alternatives Considered

- Dual-master task control (rejected — increases coordination cost and drift risk).
- Proprietary orchestration adapter as primary (rejected — vendor lock-in).
- Local-first runtime with optional Docker (rejected — inconsistent environments).

---

## Consequences

- Collaboration flows become IDE-neutral and provider-pluggable.
- Operational complexity decreases because one task source controls lifecycle state.
- Migration cost is front-loaded due to hard cleanup and strict policy activation.
- External integrations remain possible through adapters without core redesign.

---

## Rollback Plan

- Disable current master provider in config and restore previous provider mapping.
- After hard gate activation, rollback requires explicit architecture approval.

---

## Evidence

- Control plane lock: `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli`
  `work_tracking/control_plane_lock.py` ([source][ref-2])
- Control-plane coordination spec: [`openspec/specs/control-plane-coordination/spec.md`][ref-3]
- Provider boundary spec: [`openspec/specs/provider-boundaries/spec.md`][ref-4]
- Provider boundary: [`packages/di-effect-tooling/src/di_effect_tooling/work_tracking/`][ref-5]

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                       | Impact                                                          | Evidence                                                                     |
| ------- | ---------- | ------------ | ----------------------------------------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Move superseded DEC to archive and normalize metadata | Transfers current authority to the superseding decision record. | frontmatter + [Decision Change Ledger](#decision-change-ledger)              |
| 1.0     | 2026-04-14 | Superseded   | Mark historical control-plane model superseded        | Transfers current authority to the superseding decision record. | frontmatter supersession + [Decision Change Ledger](#decision-change-ledger) |

[ref-1]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py
[ref-2]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py
[ref-3]: ../../../openspec/specs/control-plane-coordination/spec.md
[ref-4]: ../../../openspec/specs/provider-boundaries/spec.md
[ref-5]: ../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/
[ref-6]: ../accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md
[ref-7]: ../accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md
