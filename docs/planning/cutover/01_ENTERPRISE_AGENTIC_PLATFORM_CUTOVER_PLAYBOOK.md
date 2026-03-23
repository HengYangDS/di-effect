# Enterprise Agentic Platform Cutover Playbook

- **Status**: Active
- **Last Updated**: 2026-03-10
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define the complete implementation route for a Docker-first, GitLab-first, IDE-agnostic operating model for human plus multi-agent collaboration.

---

## Design Invariants

- One task source of truth: GitLab.
- One spec source of truth: OpenSpec.
- One runtime truth: Docker-first execution path.
- One recovery contract: checkpoint and handoff protocol.
- No compatibility residue after cutover acceptance.

---

## Stage Plan

1. Baseline alignment.
1. Provider readiness.
1. Authority lock.
1. Runtime enforcement.
1. Docs governance.
1. Drift control.
1. Legacy erasure.
1. Operational closeout.

---

## Deliverables By Stage

| Stage ID               | Deliverables                                      | Acceptance Gate                        |
| ---------------------- | ------------------------------------------------- | -------------------------------------- |
| `baseline_alignment`   | Baseline inventory, migration manifest, owner map | Manifest approved                      |
| `provider_readiness`   | `WorkProvider` contract and readiness preflight   | All task flows resolve via provider    |
| `authority_lock`       | Single-master control-plane lock and sentinel     | No dual-master task source detected    |
| `runtime_enforcement`  | Docker-only policy and release runtime            | Host bypass blocked for critical flows |
| `docs_governance`      | Docs contracts and runbook synchronization        | Docs checks fail on violations         |
| `drift_control`        | Drift report pipeline and remediation loop        | Drift backlog process is automated     |
| `legacy_erasure`       | Legacy path and term cleanup report               | Zero unresolved legacy findings        |
| `operational_closeout` | Production operating playbook and closeout pack   | Pilot epics finish end-to-end          |

---

## Implementation Boundaries

- JetBrains and VSCode are both supported.
- YouTrack is optional through adapter integration.
- GitHub support remains optional for future open-source release paths.
- Enterprise default repository and workflow remain GitLab-first.

---

## Companion Documents

- [Archive: Enterprise Agentic Full Picture Blueprint](../00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md)
- [Toolchain Integration and Replacement Matrix](05_TOOLCHAIN_INTEGRATION_AND_REPLACEMENT_MATRIX.md)
- [Unattended Execution Full Roadmap](06_UNATTENDED_EXECUTION_FULL_ROADMAP.md)
- [Provider Readiness Boundary Productionization Plan](09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md)
- [Archive: Authority Lock GitLab Single-Master Plan](../00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md)
- [Provider-Authority Acceptance Gate Catalog](11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md)
- [Cutover Stage Orchestration Protocol](12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md)
- [Operational Closeout Pilot Checklist And Dry-Run](15_OPERATIONAL_CLOSEOUT_PILOT_CHECKLIST_AND_DRY_RUN.md)

---

## Minimum Evidence Set

- Cutover decision and spec are published.
- Rollout checkpoints are captured for every stage.
- Gate logs are attached for each acceptance step.
- Cleanup report confirms no legacy residue.

---

## Exit Criteria

- The platform can continue execution across independent chats without losing context.
- New contributors can recover current stage and next action in less than 10 minutes.
- Policy checks prevent reintroduction of replaced paths or superseded control logic.
