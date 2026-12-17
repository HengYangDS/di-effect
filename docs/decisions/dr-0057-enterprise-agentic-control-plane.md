---
subject: di-effect:decision:enterprise-agentic-control-plane
role: decision
state: canonical
decision_id: DR-0057
decision_status: superseded
date: 2026-03-08
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  superseded_by: DR-0046
  formerly: DEC-006
  restored_from: 3bdc6e80e:docs/decisions/dec/archive/dec-006-enterprise-agentic-control-plane.md
---

# DR-0057: Enterprise Agentic Control Plane

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.1
- **Scope**: Historical control-plane model | Provider boundary | Archive
- **Reference map**: [DEC Index](README.md)

## Summary

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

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

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

The project has mature governance scripts and multiple integrations. Control-plane ownership must be
explicit to support human + multi-agent collaboration and cross-dialog recoverability.

---

## Decision

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- A single master provider controls task lifecycle state transitions. At the time this decision was
  accepted, that master was configured through the then-current control-plane policy and validated
  via `control_plane_lock.py`.
- A `WorkProvider` / `ControlPlanePort` boundary is mandatory to keep provider integrations
  replaceable.
- Non-master providers operate as mirrors or read-only adapters.
- OpenSpec documents remain mandatory for durable design and change governance.
- Docker-first runtime is mandatory for policy and release-critical workflows.
- The original target state assumed no compatibility residue after cutover acceptance; this was
  relaxed and redefined in a follow-up decision by [DEC-009][ref-7].

---

## Alternatives Considered

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Dual-master task control (rejected — increases coordination cost and drift risk).
- Proprietary orchestration adapter as primary (rejected — vendor lock-in).
- Local-first runtime with optional Docker (rejected — inconsistent environments).

---

## Consequences

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Collaboration flows become IDE-neutral and provider-pluggable.
- Operational complexity decreases because one task source controls lifecycle state.
- Migration cost is front-loaded due to hard cleanup and strict policy activation.
- External integrations remain possible through adapters without core redesign.

---

## Rollback Plan

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Disable current master provider in config and restore previous provider mapping.
- After hard gate activation, rollback requires explicit architecture approval.

---

## Evidence

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Control plane lock: `work_tracking/control_plane_lock.py`
- Control-plane coordination spec: `openspec/specs/control-plane-coordination/spec.md`
- Provider boundary spec: `openspec/specs/provider-boundaries/spec.md`
- Provider boundary: `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/`

---

## Decision Change Ledger

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

| Version | Date       | Change Class | Authority Delta                                       | Impact                                                          | Evidence                                                                     |
| ------- | ---------- | ------------ | ----------------------------------------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Move superseded DEC to archive and normalize metadata | Transfers current authority to the superseding decision record. | frontmatter + [Decision Change Ledger](#decision-change-ledger)              |
| 1.0     | 2026-04-14 | Superseded   | Mark historical control-plane model superseded        | Transfers current authority to the superseding decision record. | frontmatter supersession + [Decision Change Ledger](#decision-change-ledger) |

[ref-6]: dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md
[ref-7]: dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md
