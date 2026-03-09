# Unattended Execution Full Roadmap

- **Status**: Active
- **Last Updated**: 2026-03-09
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define the complete unattended delivery route from current state to final cutover, with mandatory
evidence at each stage boundary.

---

## Phase Ledger

| Phase | Objective                                      | Mandatory Outputs                                              | Exit Gate                                |
| ----- | ---------------------------------------------- | -------------------------------------------------------------- | ---------------------------------------- |
| P0    | OpenSpec and planning baseline convergence     | Finalized spec/decision/change docs, registry sync             | OpenSpec + registry checks pass          |
| P1    | Provider boundary productionization            | Provider-ready bootstrap/workflow, profile-provider validation | Provider tests + MCP gate checks pass    |
| P2    | GitLab-first control-plane lock                | Task flows resolved through provider layer                     | No dual-master task source detected      |
| P3    | Docker-first runtime lock                      | Gate-critical and release-critical flows on Docker path        | Local bypass blocked for critical flows  |
| P4    | SpecKitty + parallel execution standardization | Work package templates and package-level evidence              | Parallel package isolation checks pass   |
| P5    | SpecFact drift governance activation           | Drift report pipeline and remediation loop                     | Drift backlog process is automated       |
| P6    | Legacy sentinel hard cleanup                   | Legacy path/term/command removal report                        | Zero unresolved legacy sentinel findings |
| P7    | Full-picture operational close                 | Final governance report and runbook closeout                   | End-to-end pilot epics complete          |

---

## Phase Companion Documents

- P1:
  [P1 Provider Boundary Productionization Plan](07_P1_PROVIDER_BOUNDARY_PRODUCTIONIZATION_PLAN.md)
- P2:
  [P2 GitLab-First Control Plane Lock Plan](08_P2_GITLAB_FIRST_CONTROL_PLANE_LOCK_PLAN.md)
- P1/P2 shared gates:
  [P1/P2 Acceptance Gate Catalog](09_P1_P2_ACCEPTANCE_GATE_CATALOG.md)

---

## Immediate Execution Sequence (Unattended)

1. Refresh provider readiness and MCP profile compatibility.
1. Run bootstrap dry-run for selected provider and profile.
1. Run agentic workflow preflight and stage gates.
1. Capture checkpoint and handoff after each phase movement.
1. Sync runbook inventory and quality inventory artifacts.
1. Update OpenSpec change evidence and continue to next phase.

---

## Mandatory Command Baseline

Provider-ready precondition for GitLab-first:

- `DI_EFFECT_GITLAB_URL`
- `DI_EFFECT_GITLAB_TOKEN`
- `DI_EFFECT_GITLAB_PROJECT_ID`

```powershell
python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready
python scripts/ops/bootstrap_agentic_team_workspace.py --mcp-profile gitlab-first --work-provider gitlab
python scripts/run/run_agentic_workflow.py --mcp-profile gitlab-first --work-provider gitlab --profile standard
python scripts/ops/capture_rollout_checkpoint.py --phase <phase-id> --next-action "<next-action>"
python -m scripts.maintenance.run_p0_p7_rollout --fast --env-file .config/env/tools/.env.tools.local
```

Automation contract:
[P0-P7 Autonomous Orchestration Protocol](10_P0_P7_AUTONOMOUS_ORCHESTRATION_PROTOCOL.md)

---

## Evidence Contract

- Each phase must attach:
  - gate results
  - test results
  - OpenSpec references
  - checkpoint and handoff ids
  - rollback hint
- Missing evidence blocks phase closure.

---

## Failure and Rollback Policy

- Stop on required-step failure unless explicitly configured otherwise with documented reason.
- On provider mismatch, fail fast and realign profile/provider selection before edits.
- On unrecoverable gate failure, revert phase-local change set and resume from latest valid
  checkpoint.

---

## No-Legacy Enforcement

- Legacy paths, terms, and superseded command variants are treated as policy violations.
- Compatibility shims are prohibited once their replacement phase exits.
- Every cleanup action must update OpenSpec change notes and registry references.

---

## Completion Definition

Roadmap is complete only when:

- phases P0 through P7 are all closed with evidence;
- all required checks are green on target branch;
- no unresolved legacy sentinel findings remain;
- human and multi-agent operators can recover context without hidden chat memory.

