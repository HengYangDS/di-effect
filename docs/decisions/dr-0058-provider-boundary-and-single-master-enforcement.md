---
subject: di-effect:decision:provider-boundary-and-single-master-enforcement
role: decision
state: canonical
decision_id: DR-0058
decision_status: superseded
date: 2026-03-08
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  superseded_by: DR-0046
  formerly: DEC-007
  restored_from: 3bdc6e80e:docs/decisions/dec/archive/dec-007-provider-boundary-and-single-master-enforcement.md
---

# DR-0058: Provider Boundary and Single-Master Enforcement

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.1
- **Scope**: Historical provider boundary enforcement | Archive
- **Reference map**: [DEC Index](README.md)

## Summary

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Enforce stage-hard governance for `provider_readiness` and `authority_lock`.
- `provider_readiness`: provider boundary must be runtime-enforced and preflight-validated.
- `authority_lock`: single-master control-plane lock is mandatory.
- Non-master providers remain adapter endpoints only; they cannot become authoritative task truth.

---

## Context

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

The architecture defines a single-master provider direction, but unattended execution requires hard
stage gates to prevent dual-master drift and hidden operator state.

---

## Decision

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- The master provider (as declared in the control plane lock) is the only authoritative lifecycle
  source for task state transitions.
- `WorkProvider` / `ControlPlanePort` boundary is mandatory for all task lifecycle writes.
- Non-master providers are optional and adapter-only.
- Stage checkpoints with evidence are mandatory at provider and authority boundaries.
- Stage closure is blocked on any unresolved gate failure.

---

## Alternatives Considered

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Soft governance with best-effort provider preflight (rejected — insufficient for unattended
  execution).
- Dual-master during migration with manual reconciliation (rejected — drift risk).

---

## Consequences

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Control-plane ownership is explicit and auditable.
- Human and multi-agent runs can resume from durable checkpoints.
- Migration friction increases short term due to strict gate requirements.
- Long-term operational ambiguity and coordination overhead are reduced.

---

## Rollback Plan

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

1. Stop stage progression immediately when single-master invariants fail.
1. Revert stage-local control-plane updates as one unit.
1. Restore from latest valid checkpoint and rerun provider-authority gates.
1. Any temporary bypass requires explicit architecture approval.

---

## Evidence

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

- Control plane lock: `work_tracking/control_plane_lock.py`
- Control-plane coordination spec: `openspec/specs/control-plane-coordination/spec.md`
- Provider boundary spec: `openspec/specs/provider-boundaries/spec.md`

---

## Decision Change Ledger

> Superseded by [DR-0046](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md) on
> 2026-04-07. This record no longer governs.

| Version | Date       | Change Class | Authority Delta                                       | Impact                                                          | Evidence                                                                     |
| ------- | ---------- | ------------ | ----------------------------------------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Move superseded DEC to archive and normalize metadata | Transfers current authority to the superseding decision record. | frontmatter + [Decision Change Ledger](#decision-change-ledger)              |
| 1.0     | 2026-03-22 | Superseded   | Mark provider boundary enforcement superseded         | Transfers current authority to the superseding decision record. | frontmatter supersession + [Decision Change Ledger](#decision-change-ledger) |
