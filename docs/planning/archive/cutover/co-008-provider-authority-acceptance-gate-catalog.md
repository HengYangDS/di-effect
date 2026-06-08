---
Status: stable
Date: 2026-04-14
---

# Provider-Authority Acceptance Gate Catalog

- **Status**: Archived
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../README.md)
- **Owner**: Architecture Committee

## Purpose

Provide one consolidated gate catalog for stages `provider_readiness` and `authority_lock`,
including objective pass criteria, evidence requirements, and stop conditions.

---

## Canonical Override

This gate catalog is kept for migration continuity. Authoritative gate baseline is:

- [`bp-004-implementation-program-and-residue-erasure.md`][ref-1]
- [`bp-007-w0-baseline-freeze-conflict-matrix.md`][ref-2]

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
| `authority_lock`     | AL-G4   | Historical path cleanup      | Cleanup ledger and blocked command evidence                 | Historical path remains writable             |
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

Command sources: [`provider.py`][ref-3], [`provider_contract.py`][ref-4],
[`run_agentic_workflow.py`][ref-5], [`workflow_summary.py`][ref-6], [`ssot.py`][ref-7], and
[`capture_rollout_checkpoint.py`][ref-8].

```powershell
di-effect repo check runtime work-tracking provider-status --provider gitlab --mcp-profile agentic-team --allow-adapter-mode --require-ready
di-effect repo check runtime work-tracking provider-contract
di-effect repo workflow agentic --mcp-profile agentic-team --work-provider gitlab --allow-adapter-work-provider --profile standard
di-effect control-plane check workflow-summary
di-effect repo check governance policy-ssot
di-effect repo governance report weekly --stage provider_readiness --next-action "advance to authority_lock"
di-effect repo governance report weekly --stage authority_lock --next-action "advance to runtime_enforcement"
```

---

## Exit Rule

Provider-authority planning is execution-ready only when all gates have objective pass criteria,
assigned owners, and reproducible evidence paths.

[ref-1]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-2]: ../../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/cli/provider.py
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/provider_contract.py
[ref-5]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py
[ref-6]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime/workflow_summary.py
[ref-7]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/authority/ssot.py
[ref-8]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/artifacts/cycle.py
