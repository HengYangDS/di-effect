---
id: SPEC-0008-provider-boundary-and-control-plane-lock
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Define provider-readiness and authority-lock execution contracts for provider boundary productionization and GitLab-first single-master control.
links:
  decision: decisions/active/0007-provider-boundary-and-single-master-enforcement.md
  change: changes/active/2026-03-08-provider-readiness-authority-lock-doc-first-implementation-pack.md
ssot_refs:
  - docs/ssot/planning/02/09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md
  - docs/ssot/planning/00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md
  - docs/ssot/planning/02/11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md
  - docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md
---

# Provider Boundary and Control Plane Lock

---

## Summary

This spec defines execution contracts for stages `provider_readiness` and `authority_lock`.
`provider_readiness` productionizes provider boundary runtime behavior.
`authority_lock` enforces GitLab-first single-master control-plane ownership.

---

## Context

The repository already has baseline design and roadmap docs, but stage-level contracts need sharper acceptance gates and adapter boundaries so unattended execution does not regress into dual-master or hidden-state operation.

---

## Goals

- Make provider policy and runtime behavior deterministic in `provider_readiness`.
- Enforce single-master control-plane ownership in `authority_lock`.
- Keep YouTrack and legacy task orchestrator in adapter/orchestration roles only.
- Require recoverable checkpoint/handoff evidence at stage boundaries.

---

## Non-Goals

- No replacement of GitLab as authoritative task lifecycle source in `authority_lock`.
- No IDE-specific workflow logic as source of truth.
- No dual-master write path retained after authority-lock closure.

---

## Scope

- Policy and runtime contracts for provider selection and readiness.
- Adapter boundary contracts for YouTrack and legacy task orchestrator.
- Gate catalog, stop conditions, and evidence requirements for provider-authority stages.
- OpenSpec and SSOT synchronization for all stage evidence.

---

## Interfaces

- `WorkProvider` remains the only lifecycle write interface for task state.
- `ProviderReadiness` contract:
  - `resolve(policy, env) -> provider_state`
  - `require_ready(provider_state) -> ok | failure(reason_code)`
- `ControlPlaneLock` contract:
  - `assert_single_master(snapshot) -> pass | dual_master_violation`
- `StageCheckpoint` contract:
  - `capture(stage, gate_results, next_action) -> checkpoint_id`

---

## Data Contracts

- Provider-readiness checkpoint must include:
  - active provider, profile, readiness result
  - failed/blocked combinations with reason codes
  - gate evidence links
- Authority-lock checkpoint must include:
  - authoritative master id
  - adapter mode report for YouTrack and legacy task orchestrator
  - dual-master sentinel report with unresolved count

---

## Alternatives

- Keep provider boundary soft and rely on convention.
- Keep YouTrack/GitLab dual-master with manual reconciliation.
- Let legacy task orchestrator become a parallel lifecycle authority.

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

- All provider-readiness gates in the catalog pass with reproducible evidence.
- All authority-lock gates in the catalog pass with zero unresolved dual-master findings.
- GitLab is enforced as single master in runtime and policy checks.
- YouTrack and legacy task orchestrator operate only in allowed adapter/orchestrator roles.
- Stage checkpoints restore context without hidden chat memory.

---

## Validation

- `python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready`
- `python scripts/run/run_agentic_workflow.py --mcp-profile agentic-team-gitlab --work-provider gitlab --profile standard`
- `python scripts/checks/check_policy_ssot_guard.py`
- `python scripts/ops/capture_rollout_checkpoint.py --stage provider_readiness --next-action "advance to authority_lock"`
- `python scripts/ops/capture_rollout_checkpoint.py --stage authority_lock --next-action "advance to runtime_enforcement"`

---

## Rollout

1. Publish provider-authority companion docs and gate catalog.
1. Apply provider boundary runtime checks (`provider_readiness`).
1. Activate single-master lock and dual-master sentinel (`authority_lock`).
1. Record checkpoints and close stage evidence loops.
1. Advance to `runtime_enforcement` only after full provider-authority gate pass.

---

## Open Questions

- Should YouTrack adapter synchronization default to read-only or controlled write-back mode?
- What is the strict timeout and retry policy for provider-readiness preflight in unattended runs?
- Which sentinel signal should be considered fatal versus warning during early authority-lock pilots?

---

## SpecKit Checkpoints

- Intake: confirm provider-authority stage boundaries and success metrics.
- Shape: define provider/runtime/control-plane contracts and evidence requirements.
- Validate: execute gate catalog and checkpoint restoration simulation.
- Deliver: publish OpenSpec deltas and close provider-authority readiness baseline.
