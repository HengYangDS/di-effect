# Authority Lock GitLab Single-Master Plan

- **Status**: Transitional
- **Last Updated**: 2026-03-31
- **Current Authority**: [BP-002 Local-First Pluggable Architecture](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md); [BP-004 Implementation Program and Legacy Erasure](../../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md); [BP-013 Active Scope Guard and Provider Contract Decoupling](../../../operations/blueprint/bp-013-active-scope-guard-and-provider-contract-decoupling.md)
- **Archive Candidate**: Yes. Move to archive when authority-lock operation is fully covered by blueprint runbooks and cutover evidence.
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../cutover/README.md)
- **Owner**: Architecture Committee

## Purpose

Define the docs-first execution contract for stage `authority_lock`: enforce GitLab-first single-master task control and remove dual-master ambiguity.

______________________________________________________________________

## Canonical Override

This file is migration-stage guidance only. Current authority is:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
- [`docs/operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md`](../../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)
- [`docs/operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md`](../../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md)

Legacy runtime brand terms in this file are historical planning residue only.

______________________________________________________________________

## Scope

- Control-plane ownership model and single-master invariants.
- Adapter rules for YouTrack and other non-authoritative orchestration adapters.
- Policy gates that block dual-master writes.
- Migration and cleanup rules for legacy task paths.

______________________________________________________________________

## Single-Master Invariants

- GitLab is the only authoritative task lifecycle source.
- YouTrack may exist only as an adapter/sync surface.
- TaskMaster AI may orchestrate decomposition/execution, but cannot be task truth.
- No workflow may write lifecycle state to two masters in one stage.
- Stage closure is blocked if any dual-master trace remains.

______________________________________________________________________

## Deliverables

| Deliverable             | Description                                          | Owner         | Required |
| ----------------------- | ---------------------------------------------------- | ------------- | -------- |
| Control Plane Contract  | Written source-of-truth rules and adapter boundaries | Architecture  | Yes      |
| Dual-Master Sentinel    | Check/report that detects split ownership            | Engineering   | Yes      |
| Summary Contract Guard  | Check/report that validates workflow lock evidence   | Engineering   | Yes      |
| Adapter Mode Definition | YouTrack and TaskMaster operating modes              | Architecture  | Yes      |
| Legacy Cleanup Ledger   | Removed paths, commands, and terms for control plane | PM/Automation | Yes      |
| Cutover Evidence Pack   | Gate results and migration proof                     | QA            | Yes      |

______________________________________________________________________

## Execution Sequence

1. Freeze single-master policy and adapter-only semantics.
1. Inventory all task-writing paths and classify by master/adapter role.
1. Disable or reroute dual-master write paths.
1. Activate dual-master sentinel gate in default pipeline.
1. Run pilot workflow and confirm GitLab-only lifecycle authority.
1. Record cleanup ledger and checkpoint/handoff artifacts.
1. Update OpenSpec evidence and declare `authority_lock` closure.

______________________________________________________________________

## Acceptance Gates

| Gate ID | Gate                   | Pass Condition                                              |
| ------- | ---------------------- | ----------------------------------------------------------- |
| AL-G1   | Single-Master Policy   | Policy checks confirm GitLab-first authority                |
| AL-G2   | Adapter Isolation      | YouTrack/TaskMaster run only in adapter mode                |
| AL-G3   | Dual-Master Sentinel   | No unresolved dual-master findings                          |
| AL-G4   | Migration Completeness | Legacy control-plane paths are removed or blocked           |
| AL-G5   | Recovery Readiness     | Checkpoint/handoff captures cutover state and next actions  |
| AL-G6   | Summary Contract Guard | Workflow summary lock schema is valid for all evidence runs |

Mandatory command baseline:

```powershell
python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready
python scripts/run/run_agentic_workflow.py --mcp-profile gitlab-first --work-provider gitlab --profile standard
python scripts/checks/check_agentic_workflow_summary_contract.py
python scripts/checks/check_policy_ssot_guard.py
python scripts/ops/capture_rollout_checkpoint.py --stage authority_lock --next-action "advance to runtime_enforcement"
```

______________________________________________________________________

## Adapter Policy

| System        | Allowed Role                             | Forbidden Role                    |
| ------------- | ---------------------------------------- | --------------------------------- |
| GitLab        | Primary task lifecycle authority         | Adapter-only mirror               |
| YouTrack      | Optional adapter view/sync endpoint      | Primary lifecycle authority       |
| TaskMaster AI | Planner/orchestrator using provider APIs | Independent task lifecycle source |

______________________________________________________________________

## Risks and Rollback

- Risk: hidden write path keeps dual-master behavior alive.
- Risk: adapter misuse reintroduces ownership ambiguity.

Rollback policy:

1. Freeze new lifecycle transitions.
1. Re-enable last known good single-master route only.
1. Restore prior checkpoint and reopen `authority_lock` gate set.

______________________________________________________________________

## Exit Criteria

`authority_lock` is complete only when GitLab-first single-master behavior is enforced by policy and runtime, adapter boundaries are verified, and legacy dual-master residue is zero.

______________________________________________________________________

## Archive Candidate Exit Conditions

1. Single-master authority lock procedures and rollback are fully implemented in active blueprint/cutover runbooks.
1. Latest live evidence confirms no dual-master drift and no dependency on this file for day-to-day operation.
1. A full migration window passes with this file referenced only as historical context.
