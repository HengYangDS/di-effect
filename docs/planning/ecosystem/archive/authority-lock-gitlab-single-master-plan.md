---
Status: stable
Date: 2026-04-14
---

# Authority Lock GitLab Single-Master Plan

- **Status**: Archived
- **Last Updated**: 2026-03-31
- **Current Authority**: [BP-002 Local-First Pluggable Architecture][ref-1];
  [BP-004 Implementation Program and Residue Erasure][ref-2];
  [BP-013 Active Scope Guard and Provider Contract Decoupling][ref-3]
- **Archive Candidate**: Yes. Move to archive when authority-lock operation is fully covered by
  blueprint runbooks and cutover evidence.
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../cutover/README.md)
- **Owner**: Architecture Committee

## Purpose

Define the docs-first execution contract for stage `authority_lock`: enforce GitLab-first
single-master task control and remove dual-master ambiguity.

---

## Canonical Override

This file is migration-stage guidance only. Current authority is:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`][ref-4]
- `docs/operations/blueprint/bp-004-implementation-program-and-residue-erasure.md` ([source][ref-5])
- [`docs/operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md`][ref-6]

Historical runtime brand terms in this file are historical planning residue only.

---

## Scope

- Control-plane ownership model and single-master invariants.
- Adapter rules for YouTrack and other non-authoritative orchestration adapters.
- Policy gates that block dual-master writes.
- Migration and cleanup rules for historical task paths.

---

## Single-Master Invariants

- GitLab is the only authoritative task lifecycle source.
- YouTrack may exist only as an adapter/sync surface.
- TaskMaster AI may orchestrate decomposition/execution, but cannot be task truth.
- No workflow may write lifecycle state to two masters in one stage.
- Stage closure is blocked if any dual-master trace remains.

---

## Deliverables

| Deliverable               | Description                                          | Owner         | Required |
| ------------------------- | ---------------------------------------------------- | ------------- | -------- |
| Control Plane Contract    | Written source-of-truth rules and adapter boundaries | Architecture  | Yes      |
| Dual-Master Sentinel      | Check/report that detects split ownership            | Engineering   | Yes      |
| Summary Contract Guard    | Check/report that validates workflow lock evidence   | Engineering   | Yes      |
| Adapter Mode Definition   | YouTrack and TaskMaster operating modes              | Architecture  | Yes      |
| Historical Cleanup Ledger | Removed paths, commands, and terms for control plane | PM/Automation | Yes      |
| Cutover Evidence Pack     | Gate results and migration proof                     | QA            | Yes      |

---

## Execution Sequence

1. Freeze single-master policy and adapter-only semantics.
1. Inventory all task-writing paths and classify by master/adapter role.
1. Disable or reroute dual-master write paths.
1. Activate dual-master sentinel gate in default pipeline.
1. Run pilot workflow and confirm GitLab-only lifecycle authority.
1. Record cleanup ledger and checkpoint/handoff artifacts.
1. Update OpenSpec evidence and declare `authority_lock` closure.

---

## Acceptance Gates

| Gate ID | Gate                   | Pass Condition                                              |
| ------- | ---------------------- | ----------------------------------------------------------- |
| AL-G1   | Single-Master Policy   | Policy checks confirm GitLab-first authority                |
| AL-G2   | Adapter Isolation      | YouTrack/TaskMaster run only in adapter mode                |
| AL-G3   | Dual-Master Sentinel   | No unresolved dual-master findings                          |
| AL-G4   | Migration Completeness | Historical control-plane paths are removed or blocked       |
| AL-G5   | Recovery Readiness     | Checkpoint/handoff captures cutover state and next actions  |
| AL-G6   | Summary Contract Guard | Workflow summary lock schema is valid for all evidence runs |

Mandatory command baseline:

```powershell
di-effect repo check runtime work-tracking provider-status --provider gitlab --mcp-profile agentic-team --allow-adapter-mode --require-ready
di-effect repo workflow agentic --mcp-profile agentic-team --work-provider gitlab --allow-adapter-work-provider --profile standard
di-effect control-plane check workflow-summary
di-effect repo check governance policy-ssot
di-effect repo governance report weekly --stage authority_lock --next-action "advance to runtime_enforcement"
```

---

## Adapter Policy

| System        | Allowed Role                             | Forbidden Role                    |
| ------------- | ---------------------------------------- | --------------------------------- |
| GitLab        | Primary task lifecycle authority         | Adapter-only mirror               |
| YouTrack      | Optional adapter view/sync endpoint      | Primary lifecycle authority       |
| TaskMaster AI | Planner/orchestrator using provider APIs | Independent task lifecycle source |

---

## Risks and Rollback

- Risk: hidden write path keeps dual-master behavior alive.
- Risk: adapter misuse reintroduces ownership ambiguity.

Rollback policy:

1. Freeze new lifecycle transitions.
1. Re-enable last known good single-master route only.
1. Restore prior checkpoint and reopen `authority_lock` gate set.

---

## Exit Criteria

`authority_lock` is complete only when GitLab-first single-master behavior is enforced by policy and
runtime, adapter boundaries are verified, and historical dual-master residue is zero.

---

## Archive Candidate Exit Conditions

1. Single-master authority lock procedures and rollback are fully implemented in active
   blueprint/cutover runbooks.
1. Latest live evidence confirms no dual-master drift and no dependency on this file for day-to-day
   operation.
1. A full migration window passes with this file referenced only as historical context.

[ref-1]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-2]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-3]: ../../../operations/blueprint/bp-013-active-scope-guard-and-provider-contract-decoupling.md
[ref-4]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-5]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-6]: ../../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md
