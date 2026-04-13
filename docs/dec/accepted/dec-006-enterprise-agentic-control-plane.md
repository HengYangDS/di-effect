---
id: DEC-006-enterprise-agentic-control-plane
status: superseded
owner: architecture-committee
date: 2026-03-08
updated: 2026-03-22
summary: Adopt single-master work-tracking control plane with provider adapter boundary, OpenSpec governance, and Docker-first runtime.
supersedes:
superseded_by:
  - DEC-009-worktree-first-local-collaboration-and-gitlab-projection
links:

  - openspec/specs/control-plane-coordination/spec.md
  - openspec/specs/provider-boundaries/spec.md
---

# Enterprise Agentic Control Plane

- **Last Updated**: 2026-03-22
- **Status**: Superseded
- **Reference map**: [DEC Index](../README.md)

## Summary

- Enforce a single-master work-tracking control plane (currently YouTrack) with adapter
  boundary isolation via `ControlPlanePort`.
- Keep OpenSpec as repo-level design governance and enforce Docker-first runtime execution.
- Provider adapters (GitLab, YouTrack) are pluggable through `WorkProvider` boundary.

______________________________________________________________________

## Context

The project has mature governance scripts and multiple integrations. Control-plane
ownership must be explicit to support human + multi-agent collaboration and
cross-dialog recoverability.

______________________________________________________________________

## Decision

- A single master provider controls task lifecycle state transitions. The master is configured via
  [`check_work_tracking_control_plane_lock.py`](../../../scripts/checks/check_work_tracking_control_plane_lock.py).
- A `WorkProvider` / `ControlPlanePort` boundary is mandatory to keep provider
  integrations replaceable.
- Non-master providers operate as mirrors or read-only adapters.
- OpenSpec documents remain mandatory for durable design and change governance.
- Docker-first runtime is mandatory for policy and release-critical workflows.
- After cutover acceptance, no compatibility residue is retained.

______________________________________________________________________

## Alternatives Considered

- Dual-master task control (rejected — increases coordination cost and drift risk).
- Proprietary orchestration adapter as primary (rejected — vendor lock-in).
- Local-first runtime with optional Docker (rejected — inconsistent environments).

______________________________________________________________________

## Consequences

- Collaboration flows become IDE-neutral and provider-pluggable.
- Operational complexity decreases because one task source controls lifecycle state.
- Migration cost is front-loaded due to hard cleanup and strict policy activation.
- External integrations remain possible through adapters without core redesign.

______________________________________________________________________

## Rollback Plan

- Disable current master provider in config and restore previous provider mapping.
- After hard gate activation, rollback requires explicit architecture approval.

______________________________________________________________________

## Evidence

- Control plane lock: [`scripts/checks/check_work_tracking_control_plane_lock.py`](../../../scripts/checks/check_work_tracking_control_plane_lock.py)
- Control-plane coordination spec:
  [`openspec/specs/control-plane-coordination/spec.md`](../../../openspec/specs/control-plane-coordination/spec.md)
- Provider boundary spec:
  [`openspec/specs/provider-boundaries/spec.md`](../../../openspec/specs/provider-boundaries/spec.md)
- Provider boundary:
  [`packages/di-effect-tooling/src/di_effect_tooling/work_tracking/`](../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/)
