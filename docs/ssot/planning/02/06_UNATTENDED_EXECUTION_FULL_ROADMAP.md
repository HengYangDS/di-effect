# Unattended Execution Full Roadmap

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define the complete unattended delivery route from current state to final cutover, with mandatory
evidence at each stage boundary.

---

## Canonical Override

This file is retained as migration guidance. Current authority is:

- `docs/local-first-decoupling-blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md`
- `docs/local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`
- `docs/local-first-decoupling-blueprint/06_W0_BASELINE_FREEZE_CONFLICT_MATRIX.md`

---

## Stage Ledger

| Stage ID               | Objective                                  | Mandatory Outputs                                                         | Exit Gate                                |
| ---------------------- | ------------------------------------------ | ------------------------------------------------------------------------- | ---------------------------------------- |
| `baseline_alignment`   | OpenSpec and planning baseline convergence | Finalized spec/decision/change docs, registry sync                        | OpenSpec and registry checks pass        |
| `provider_readiness`   | Provider boundary productionization        | Provider-ready bootstrap/workflow, profile-provider validation            | Provider tests and MCP gate checks pass  |
| `authority_lock`       | GitLab-first control-plane lock            | Task flows resolved through provider layer                                | No dual-master task source detected      |
| `runtime_enforcement`  | Docker-first runtime lock                  | Gate-critical and release-critical flows on Docker path                   | Local bypass blocked for critical flows  |
| `docs_governance`      | Docs orchestration readiness               | Work package templates, package-level evidence, filesystem registry sync  | Package isolation and docs checks pass   |
| `drift_control`        | SpecFact drift governance activation       | Drift report pipeline, GitLab ownership sync report, and remediation loop | Drift backlog process is automated       |
| `legacy_erasure`       | Legacy sentinel hard cleanup               | Legacy path/term/command removal report                                   | Zero unresolved legacy sentinel findings |
| `operational_closeout` | Full-picture operational close             | Final governance report and runbook closeout                              | End-to-end pilot epics complete          |

---

## Stage Naming Rule

- Operator-facing planning must use semantic stage IDs from this ledger.
- Opaque progress numbering is forbidden as primary execution navigation.

---

## Stage Companion Documents

- `provider_readiness`: [Provider Readiness Boundary Productionization Plan](09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md)
- `authority_lock`: [Archive: Authority Lock GitLab Single-Master Plan](../00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md)
- Shared gates: [Provider-Authority Acceptance Gate Catalog](11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md)
- Full orchestration: [Cutover Stage Orchestration Protocol](12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md)
- Full-picture stream contract: [Archive: Enterprise Agentic Master Execution Plan](../00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md)
- Tool runtime substrate: [Agentic Toolchain Runtime Stack](08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md)
- Closeout pilot checklist: [Operational Closeout Pilot Checklist And Dry-Run](15_OPERATIONAL_CLOSEOUT_PILOT_CHECKLIST_AND_DRY_RUN.md)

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

```powershell
python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready
python -m scripts.checks.check_work_tracking_provider_contract
python scripts/ops/bootstrap_agentic_team_workspace.py --mcp-profile agentic-team-gitlab --work-provider gitlab
python scripts/run/run_agentic_workflow.py --mcp-profile agentic-team-gitlab --work-provider gitlab --profile standard
python -m scripts.maintenance.sync_specfact_drift_gitlab
python scripts/ops/capture_rollout_checkpoint.py --stage <stage-id> --next-action "<next-action>"
python -m scripts.maintenance.run_cutover_stage_rollout --fast --env-file .config/env/tools/.env.tools.local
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
- On unrecoverable gate failure, revert stage-local change set and resume from latest valid checkpoint.

---

## No-Legacy Enforcement

- Legacy paths, terms, and superseded command variants are treated as policy violations.
- Compatibility shims are prohibited once their replacement stage exits.
- Every cleanup action must update OpenSpec change notes and registry references.

---

## Completion Definition

Roadmap is complete only when:

- all listed stages are closed with evidence;
- all required checks are green on target branch;
- no unresolved legacy sentinel findings remain;
- human and multi-agent operators can recover context without hidden chat memory.
