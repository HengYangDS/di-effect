---
id: DEC-007-provider-boundary-and-single-master-enforcement
status: superseded
owner: architecture-committee
date: 2026-03-08
updated: 2026-03-22
summary: Enforce provider-readiness productionization and single-master authority lock.
supersedes:
superseded_by:
  - DEC-009-worktree-first-local-collaboration-and-gitlab-projection
links:

  - openspec/specs/control-plane-coordination/spec.md
  - openspec/specs/provider-boundaries/spec.md
---

# Provider Boundary and Single-Master Enforcement

- **Last Updated**: 2026-03-22
- **Status**: Superseded
- **Reference map**: [DEC Index](../README.md)

## Summary

- Enforce stage-hard governance for `provider_readiness` and `authority_lock`.
- `provider_readiness`: provider boundary must be runtime-enforced and preflight-validated.
- `authority_lock`: single-master control-plane lock is mandatory.
- Non-master providers remain adapter endpoints only; they cannot become authoritative
  task truth.

______________________________________________________________________

## Context

The architecture defines a single-master provider direction, but unattended execution
requires hard stage gates to prevent dual-master drift and hidden operator state.

______________________________________________________________________

## Decision

- The master provider (as declared in the control plane lock) is the only authoritative
  lifecycle source for task state transitions.
- `WorkProvider` / `ControlPlanePort` boundary is mandatory for all task lifecycle writes.
- Non-master providers are optional and adapter-only.
- Stage checkpoints with evidence are mandatory at provider and authority boundaries.
- Stage closure is blocked on any unresolved gate failure.

______________________________________________________________________

## Alternatives Considered

- Soft governance with best-effort provider preflight (rejected — insufficient for
  unattended execution).
- Dual-master during migration with manual reconciliation (rejected — drift risk).

______________________________________________________________________

## Consequences

- Control-plane ownership is explicit and auditable.
- Human and multi-agent runs can resume from durable checkpoints.
- Migration friction increases short term due to strict gate requirements.
- Long-term operational ambiguity and coordination overhead are reduced.

______________________________________________________________________

## Rollback Plan

1. Stop stage progression immediately when single-master invariants fail.
1. Revert stage-local control-plane updates as one unit.
1. Restore from latest valid checkpoint and rerun provider-authority gates.
1. Any temporary bypass requires explicit architecture approval.

______________________________________________________________________

## Evidence

- Control plane lock: [`scripts/checks/check_work_tracking_control_plane_lock.py`](../../../scripts/checks/check_work_tracking_control_plane_lock.py)
- Control-plane coordination spec:
  [`openspec/specs/control-plane-coordination/spec.md`](../../../openspec/specs/control-plane-coordination/spec.md)
- Provider boundary spec:
  [`openspec/specs/provider-boundaries/spec.md`](../../../openspec/specs/provider-boundaries/spec.md)
