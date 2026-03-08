# P1/P2 Acceptance Gate Catalog

- **Status**: Active
- **Last Updated**: 2026-03-08
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Provide one consolidated gate catalog for P1 and P2, including objective pass criteria, evidence
requirements, and stop conditions.

---

## Gate Catalog

| Phase | Gate ID | Objective                    | Required Evidence                                         | Stop Condition                               |
| ----- | ------- | ---------------------------- | --------------------------------------------------------- | -------------------------------------------- |
| P1    | P1-G1   | Provider policy integrity    | Policy check logs and resolved config snapshot            | Policy mismatch or unresolved drift          |
| P1    | P1-G2   | Runtime provider enforcement | Failure output for invalid provider/profile pair          | Invalid pair is accepted                     |
| P1    | P1-G3   | Workflow preflight readiness | Preflight success/fail output with reason codes           | Workflow starts without readiness            |
| P1    | P1-G4   | Recovery completeness        | Checkpoint id, handoff id, next action                    | Missing required checkpoint fields           |
| P1    | P1-G5   | Docs/OpenSpec sync           | Linked updates in `specs/decisions/changes` and SSOT docs | Broken reference or stale index              |
| P2    | P2-G1   | GitLab-first policy lock     | Single-master policy check output                         | Multiple masters are accepted                |
| P2    | P2-G2   | Adapter-only mode            | Adapter mode report for YouTrack/TaskMaster               | Adapter emits authoritative lifecycle writes |
| P2    | P2-G3   | Dual-master residue zero     | Sentinel report with zero unresolved findings             | Any unresolved dual-master finding           |
| P2    | P2-G4   | Legacy path cleanup          | Cleanup ledger + blocked command evidence                 | Legacy path remains writable                 |
| P2    | P2-G5   | Cutover recoverability       | P2 checkpoint + handoff package                           | Recovery requires hidden context             |
| P2    | P2-G6   | Summary schema validity      | Summary contract report for workflow lock evidence        | Missing/invalid lock schema in summary files |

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
1. A failed gate blocks phase closure immediately.
1. Gate bypass requires explicit change-note evidence and architecture approval.
1. All gate outputs must be attached to phase checkpoint records.

---

## Minimum Command Set

```powershell
python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready
python scripts/run/run_agentic_workflow.py --mcp-profile gitlab-first --work-provider gitlab --profile standard
python scripts/checks/check_agentic_workflow_summary_contract.py
python scripts/checks/check_policy_ssot_guard.py
python scripts/ops/capture_rollout_checkpoint.py --phase P1 --next-action "p2 gates"
python scripts/ops/capture_rollout_checkpoint.py --phase P2 --next-action "p3 gates"
```

---

## Exit Rule

P1/P2 planning is execution-ready only when all gates have objective pass criteria, assigned owners,
and reproducible evidence paths.
