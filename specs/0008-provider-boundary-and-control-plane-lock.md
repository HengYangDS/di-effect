---
id: SPEC-0008-provider-boundary-and-control-plane-lock
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Define P1/P2 execution contracts for provider boundary productionization and GitLab-first single-master control-plane lock.
links:
  decision: decisions/0007-provider-boundary-and-single-master-enforcement.md
  change: changes/2026-03-08-p1-p2-doc-first-implementation-pack.md
ssot_refs:
  - docs/ssot/planning/02/07_P1_PROVIDER_BOUNDARY_PRODUCTIONIZATION_PLAN.md
  - docs/ssot/planning/02/08_P2_GITLAB_FIRST_CONTROL_PLANE_LOCK_PLAN.md
  - docs/ssot/planning/02/09_P1_P2_ACCEPTANCE_GATE_CATALOG.md
  - docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md
---

# Provider Boundary and Control Plane Lock

---

## Summary

This spec defines the execution contract for P1 and P2. P1 productionizes provider boundary
runtime behavior. P2 locks control-plane ownership to GitLab-first single-master mode.

---

## Context

The repository already has baseline design and roadmap docs, but phase-level contracts need sharper
acceptance gates and adapter boundaries so unattended execution does not regress into dual-master
or hidden-state operation.

---

## Goals

- Make provider policy and runtime behavior deterministic in P1.
- Enforce single-master control-plane ownership in P2.
- Keep YouTrack and TaskMaster AI in adapter/orchestration roles only.
- Require recoverable checkpoint/handoff evidence at phase boundaries.

---

## Non-Goals

- No replacement of GitLab as authoritative task lifecycle source in P2.
- No IDE-specific workflow logic as source of truth.
- No dual-master write path retained after P2 closure.

---

## Scope

- Policy and runtime contracts for provider selection and readiness.
- Adapter boundary contracts for YouTrack and TaskMaster AI.
- Gate catalog, stop conditions, and evidence requirements for P1/P2.
- OpenSpec and SSOT synchronization for all phase evidence.

---

## Interfaces

- `WorkProvider` remains the only lifecycle write interface for task state.
- `ProviderReadiness` contract:
  - `resolve(policy, env) -> provider_state`
  - `require_ready(provider_state) -> ok | failure(reason_code)`
- `ControlPlaneLock` contract:
  - `assert_single_master(snapshot) -> pass | dual_master_violation`
- `PhaseCheckpoint` contract:
  - `capture(phase, gate_results, next_action) -> checkpoint_id`

---

## Data Contracts

- P1 checkpoint must include:
  - active provider, profile, readiness result
  - failed/blocked combinations with reason codes
  - gate evidence links
- P2 checkpoint must include:
  - authoritative master id
  - adapter mode report for YouTrack and TaskMaster AI
  - dual-master sentinel report with unresolved count

---

## Alternatives

- Keep provider boundary soft and rely on convention.
- Keep YouTrack/GitLab dual-master with manual reconciliation.
- Let TaskMaster AI become a parallel lifecycle authority.

---

## Constraints

- GitLab-first control plane for enterprise internal operations.
- Docker-first for release-critical and policy-critical execution.
- OpenSpec and SSOT must remain link-consistent and recoverable.
- No compatibility residue after cutover acceptance.

---

## Risks

- Hidden lifecycle write paths can bypass single-master lock.
- Adapter misuse can reintroduce task ownership ambiguity.
- Incomplete checkpoint payloads can break cross-dialog recovery.

---

## Acceptance Criteria

- All P1 gates in the gate catalog pass with reproducible evidence.
- All P2 gates in the gate catalog pass with zero unresolved dual-master findings.
- GitLab is enforced as single master in runtime and policy checks.
- YouTrack and TaskMaster AI operate only in allowed adapter/orchestrator roles.
- Phase checkpoints restore context without hidden chat memory.

---

## Validation

- `python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready`
- `python scripts/run/run_agentic_workflow.py --mcp-profile gitlab-first --work-provider gitlab`
  `--profile standard`
- `python scripts/checks/check_policy_ssot_guard.py`
- `python scripts/ops/capture_rollout_checkpoint.py --phase P1 --next-action "p2 gates"`
- `python scripts/ops/capture_rollout_checkpoint.py --phase P2 --next-action "p3 gates"`

---

## Rollout

1. Publish P1/P2 companion docs and gate catalog.
1. Apply provider boundary runtime checks (P1).
1. Activate single-master lock and dual-master sentinel (P2).
1. Record checkpoints and close phase evidence loops.
1. Advance to P3 only after full P1/P2 gate pass.

---

## Open Questions

- Should YouTrack adapter synchronization default to read-only or controlled write-back mode?
- What is the strict timeout and retry policy for provider-readiness preflight in unattended runs?
- Which sentinel signal should be considered fatal versus warning during early P2 pilot windows?

---

## SpecKit Checkpoints

- Intake: confirm P1/P2 phase boundaries and success metrics.
- Shape: define provider/runtime/control-plane contracts and evidence requirements.
- Validate: execute gate catalog and checkpoint restoration simulation.
- Deliver: publish OpenSpec deltas and close P1/P2 readiness baseline.
