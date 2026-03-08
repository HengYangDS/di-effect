---
id: DEC-0007-provider-boundary-and-single-master-enforcement
status: proposed
owner: architecture-committee
date: 2026-03-08
summary: Enforce provider-boundary productionization (P1) and GitLab-first single-master control-plane lock (P2).
supersedes:
superseded_by:
links:
  spec: specs/0008-provider-boundary-and-control-plane-lock.md
  change: changes/2026-03-08-p1-p2-doc-first-implementation-pack.md
ssot_refs:
  - docs/ssot/planning/02/07_P1_PROVIDER_BOUNDARY_PRODUCTIONIZATION_PLAN.md
  - docs/ssot/planning/02/08_P2_GITLAB_FIRST_CONTROL_PLANE_LOCK_PLAN.md
  - docs/ssot/planning/02/09_P1_P2_ACCEPTANCE_GATE_CATALOG.md
---

# Provider Boundary and Single-Master Enforcement

---

## Summary

Adopt phase-hard governance for P1 and P2:

- P1: provider boundary must be runtime-enforced and preflight-validated.
- P2: GitLab-first single-master control-plane lock is mandatory.

YouTrack remains an adapter endpoint, and TaskMaster AI remains an orchestration layer.

---

## Context

The current architecture already defines GitLab-first and Docker-first direction, but unattended
execution requires phase-scoped hard gates to prevent dual-master drift and hidden operator state.

---

## Decision

- GitLab is the only authoritative lifecycle source for task state transitions in P2.
- `WorkProvider` boundary is mandatory for all task lifecycle writes.
- YouTrack is optional and adapter-only; it cannot become authoritative task truth.
- TaskMaster AI is optional and orchestration-only; it cannot become lifecycle truth.
- Phase checkpoints with evidence are mandatory at P1/P2 boundaries.
- Phase closure is blocked on any unresolved gate failure.

---

## Alternatives Considered

- Keep soft governance with best-effort provider preflight.
- Allow dual-master during migration with manual reconciliation.
- Allow TaskMaster AI as parallel lifecycle source in some flows.

---

## Consequences

- Control-plane ownership is explicit and auditable.
- Human and multi-agent runs can resume from durable checkpoints.
- Migration friction increases short term due to strict gate requirements.
- Long-term operational ambiguity and coordination overhead are reduced.

---

## Rollback Plan

1. Stop phase progression immediately when single-master invariants fail.
1. Revert phase-local control-plane updates as one unit.
1. Restore from latest valid checkpoint and rerun P1/P2 gates.
1. Any temporary bypass requires explicit architecture approval and change-note evidence.

---

## Evidence

- P1/P2 companion planning docs and gate catalog are registered in SSOT.
- OpenSpec spec/change deltas define acceptance and validation contracts.
- Policy and runtime checks can enforce provider readiness and single-master behavior.
