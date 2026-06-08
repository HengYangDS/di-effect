---
Status: stable
Date: 2026-04-14
---

# Unattended Execution Full Roadmap

- **Status**: Archived
- **Last Updated**: 2026-03-27
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../README.md)
- **Owner**: Architecture Committee

## Purpose

Define the complete unattended delivery route from current state to final cutover, with mandatory
evidence at each stage boundary.

---

## Canonical Override

This file is retained as migration guidance. Current authority is:

- [`bp-002-local-first-pluggable-architecture.md`][ref-1]
- [`bp-004-implementation-program-and-residue-erasure.md`][ref-2]
- [`bp-007-w0-baseline-freeze-conflict-matrix.md`][ref-3]

---

## Stage Ledger

| Stage ID               | Objective                                  | Mandatory Outputs                                                        | Exit Gate                                    |
| ---------------------- | ------------------------------------------ | ------------------------------------------------------------------------ | -------------------------------------------- |
| `baseline_alignment`   | OpenSpec and planning baseline convergence | Finalized spec/decision/change docs, registry sync                       | OpenSpec and registry checks pass            |
| `provider_readiness`   | Provider boundary productionization        | Provider-ready bootstrap/workflow, profile-provider validation           | Provider tests and MCP gate checks pass      |
| `authority_lock`       | GitLab-first control-plane lock            | Task flows resolved through provider layer                               | No dual-master task source detected          |
| `runtime_enforcement`  | Docker-first runtime lock                  | Gate-critical and release-critical flows on Docker path                  | Local bypass blocked for critical flows      |
| `docs_governance`      | Docs orchestration readiness               | Work package templates, package-level evidence, filesystem registry sync | Package isolation and docs checks pass       |
| `drift_control`        | Drift governance activation                | Drift report pipeline, policy gates, and remediation loop                | Drift backlog process is automated           |
| `historical_erasure`   | Historical sentinel hard cleanup           | Historical path/term/command removal report                              | Zero unresolved historical sentinel findings |
| `operational_closeout` | Full-picture operational close             | Final governance report and runbook closeout                             | End-to-end pilot epics complete              |

---

## Stage Naming Rule

- Operator-facing planning must use semantic stage IDs from this ledger.
- Opaque progress numbering is forbidden as primary execution navigation.

---

## Stage Companion Documents

- `provider_readiness`: [Provider Readiness Boundary Productionization Plan][ref-4]
- `authority_lock`: [Archive: Authority Lock GitLab Single-Master Plan][ref-5]
- Shared gates: [Provider-Authority Acceptance Gate Catalog][ref-6]
- Full orchestration:
  [Cutover Stage Orchestration Protocol](co-009-cutover-stage-orchestration-protocol.md)
- Full-picture stream contract: [Archive: Enterprise Agentic Master Execution Plan][ref-7]
- Tool runtime substrate:
  [Agentic Toolchain Runtime Stack](co-006-agentic-toolchain-runtime-stack.md)
- Closeout pilot checklist: [Operational Closeout Pilot Checklist And Dry-Run][ref-8]

---

## Immediate Execution Sequence (Unattended)

1. Refresh provider readiness and MCP profile compatibility.
1. Run bootstrap dry-run for selected provider and profile.
1. Run agentic workflow preflight and stage gates.
1. Capture checkpoint and handoff after each stage movement.
1. Sync runbook inventory and quality inventory artifacts.
1. Update OpenSpec change evidence and continue to next stage.

---

## Mandatory Command Baseline

Provider-ready precondition for GitLab master profile path:

- `DI_EFFECT_GITLAB_URL`
- `DI_EFFECT_GITLAB_TOKEN`
- `DI_EFFECT_GITLAB_PROJECT_ID`
- Command sources: [`provider.py`][ref-9], [`provider_contract.py`][ref-10],
  [`bootstrap_agentic_team_workspace.py`][ref-11], [`run_agentic_workflow.py`][ref-12],
  [`check_pipeline_specs.py`][ref-13], [`capture_rollout_checkpoint.py`][ref-14],
  [`run_cutover_stage_rollout.py`][ref-15], and [`.config/env/tools/.env.tools.example`][ref-16].

```powershell
di-effect repo check runtime work-tracking provider-status --provider gitlab --mcp-profile agentic-team --allow-adapter-mode --require-ready
di-effect repo check runtime work-tracking provider-contract
di-effect repo workflow agentic --mcp-profile agentic-team --work-provider gitlab --allow-adapter-work-provider
di-effect repo workflow agentic --mcp-profile agentic-team --work-provider gitlab --allow-adapter-work-provider --profile standard
di-effect repo governance report weekly --stage <stage-id> --next-action "<next-action>"
di-effect repo temporal cycle --profile unattended --fast --env-file .config/env/tools/.env.tools.local
```

---

## Evidence Contract

- Each stage must attach:

  - gate results
  - test results
  - OpenSpec references
  - checkpoint and handoff ids
  - rollback hint

- Missing evidence blocks stage closure.

---

## Failure and Rollback Policy

- Stop on required-step failure unless explicitly configured otherwise with documented reason.
- On provider mismatch, fail fast and realign profile/provider selection before edits.
- On unrecoverable gate failure, revert stage-local change set and resume from latest valid
  checkpoint.

---

## No-Historical Enforcement

- Historical paths, terms, and superseded command variants are treated as policy violations.
- Compatibility shims are prohibited once their replacement stage exits.
- Every cleanup action must update OpenSpec change notes and registry references.

---

## Completion Definition

Roadmap is complete only when:

- all listed stages are closed with evidence;
- all required checks are green on target branch;
- no unresolved historical sentinel findings remain;
- human and multi-agent operators can recover context without hidden chat memory.

[ref-1]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-10]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/provider_contract.py
[ref-11]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/bootstrap.py
[ref-12]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py
[ref-13]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/pipeline_specs.py
[ref-14]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/artifacts/cycle.py
[ref-15]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly/cutover/projection.py
[ref-16]: ../../../../.config/env/tools/.env.tools.example
[ref-2]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-3]: ../../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md
[ref-4]: co-007-provider-readiness-boundary-productionization-plan.md
[ref-5]: co-011-authority-lock-gitlab-single-master-plan.md
[ref-6]: co-008-provider-authority-acceptance-gate-catalog.md
[ref-7]: co-003-enterprise-agentic-master-execution-plan.md
[ref-8]: ../../../operations/closeout/operational-closeout-pilot-checklist-and-dry-run.md
[ref-9]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/cli/provider.py
