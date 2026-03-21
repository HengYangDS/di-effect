---
id: DEC-0007-provider-boundary-and-single-master-enforcement
status: proposed
owner: architecture-committee
date: 2026-03-08
summary: Enforce provider-readiness productionization and GitLab-first single-master authority lock.
supersedes:
superseded_by:
links:
  spec: openspec/specs/active/0008-provider-boundary-and-control-plane-lock.md
  change: openspec/changes/active/2026-03-08-provider-readiness-authority-lock-doc-first-implementation-pack.md
ssot_refs:
  - docs/ssot/planning/02/09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md
  - docs/ssot/planning/00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md
  - docs/ssot/planning/02/11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md
---

# Provider Boundary and Single-Master Enforcement

---

## Summary

Adopt stage-hard governance for `provider_readiness` and `authority_lock`:

- `provider_readiness`: provider boundary must be runtime-enforced and preflight-validated.
- `authority_lock`: GitLab-first single-master control-plane lock is mandatory.

YouTrack remains an adapter endpoint, and optional orchestration adapters remain non-authoritative.

---

## Context

The current architecture already defines GitLab-first and Docker-first direction, but unattended execution requires hard stage gates to prevent dual-master drift and hidden operator state.

---

## Decision

- GitLab is the only authoritative lifecycle source for task state transitions in `authority_lock`.
- `WorkProvider` boundary is mandatory for all task lifecycle writes.
- YouTrack is optional and adapter-only; it cannot become authoritative task truth.
- Optional orchestration adapters are execution-only; they cannot become lifecycle truth.
- Stage checkpoints with evidence are mandatory at provider and authority boundaries.
- Stage closure is blocked on any unresolved gate failure.

---

## Alternatives Considered

- Keep soft governance with best-effort provider preflight.
- Allow dual-master during migration with manual reconciliation.
- Allow an orchestration adapter as a parallel lifecycle source in some flows.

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
1. Any temporary bypass requires explicit architecture approval and change-note evidence.

---

## Evidence

- Provider-authority companion planning docs and gate catalog are registered in SSOT.
- OpenSpec spec/change deltas define acceptance and validation contracts.
- Policy and runtime checks enforce provider readiness and single-master behavior.
