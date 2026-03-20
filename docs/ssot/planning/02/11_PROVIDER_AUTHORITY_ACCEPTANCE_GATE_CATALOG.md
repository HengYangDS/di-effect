# Provider-Authority Acceptance Gate Catalog

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Provide one consolidated gate catalog for stages `provider_readiness` and `authority_lock`,
including objective pass criteria, evidence requirements, and stop conditions.

---

## Canonical Override

This gate catalog is kept for migration continuity. Authoritative gate baseline is:

- `docs/local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`
- `docs/local-first-decoupling-blueprint/06_W0_BASELINE_FREEZE_CONFLICT_MATRIX.md`

---

## Gate Catalog

| Stage ID             | Gate ID | Objective                    | Required Evidence                                           | Stop Condition                               |
| -------------------- | ------- | ---------------------------- | ----------------------------------------------------------- | -------------------------------------------- |
| `provider_readiness` | PR-G1   | Provider policy integrity    | Policy check logs and resolved config snapshot              | Policy mismatch or unresolved drift          |
| `provider_readiness` | PR-G2   | Runtime provider enforcement | Failure output for invalid provider/profile pair            | Invalid pair is accepted                     |
| `provider_readiness` | PR-G3   | Workflow preflight readiness | Preflight success/fail output with reason codes             | Workflow starts without readiness            |
| `provider_readiness` | PR-G4   | Recovery completeness        | Checkpoint id, handoff id, next action                      | Missing required checkpoint fields           |
| `provider_readiness` | PR-G5   | Docs/OpenSpec sync           | Linked updates in OpenSpec CLI artifacts and SSOT docs      | Broken reference or stale index              |
| `authority_lock`     | AL-G1   | GitLab single-master lock    | Single-master policy check output                           | Multiple masters are accepted                |
| `authority_lock`     | AL-G2   | Adapter-only mode            | Adapter mode report for YouTrack/non-authoritative adapters | Adapter emits authoritative lifecycle writes |
| `authority_lock`     | AL-G3   | Dual-master residue zero     | Sentinel report with zero unresolved findings               | Any unresolved dual-master finding           |
| `authority_lock`     | AL-G4   | Legacy path cleanup          | Cleanup ledger and blocked command evidence                 | Legacy path remains writable                 |
| `authority_lock`     | AL-G5   | Cutover recoverability       | Authority-lock checkpoint and handoff package               | Recovery requires hidden context             |
| `authority_lock`     | AL-G6   | Summary schema validity      | Summary contract report for workflow lock evidence          | Missing or invalid lock schema in summaries  |

---

## Gate Ownership

| Role          | Responsibility                                            |
| ------------- | --------------------------------------------------------- |
| Architecture  | Define gate semantics and boundary correctness            |
| Engineering   | Implement gate execution and failure handling             |
| QA            | Validate evidence completeness and deterministic behavior |
| PM/Automation | Maintain checkpoint/handoff continuity                    |

---

## Execution Policy

1. Gates are evaluated in order and are fail-fast by default.
1. A failed gate blocks stage closure immediately.
1. Gate bypass requires explicit change-note evidence and architecture approval.
1. All gate outputs must be attached to stage checkpoint records.

---

## Minimum Command Set

```powershell
python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready
python -m scripts.checks.check_work_tracking_provider_contract
python scripts/run/run_agentic_workflow.py --mcp-profile agentic-team-gitlab --work-provider gitlab --profile standard
python scripts/checks/check_agentic_workflow_summary_contract.py
python scripts/checks/check_policy_ssot_guard.py
python scripts/ops/capture_rollout_checkpoint.py --stage provider_readiness --next-action "advance to authority_lock"
python scripts/ops/capture_rollout_checkpoint.py --stage authority_lock --next-action "advance to runtime_enforcement"
```

---

## Exit Rule

Provider-authority planning is execution-ready only when all gates have objective pass criteria,
assigned owners, and reproducible evidence paths.
