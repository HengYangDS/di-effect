# Enterprise Agentic Platform Cutover Playbook

- **Status**: Active
- **Last Updated**: 2026-03-10
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Define the complete implementation route for a Docker-first, GitLab-first, IDE-agnostic operating model for human plus multi-agent collaboration.

______________________________________________________________________

## Design Invariants

- One task source of truth: GitLab.
- One spec source of truth: OpenSpec.
- One runtime truth: Docker-first execution path.
- One recovery contract: checkpoint and handoff protocol.
- No compatibility residue after cutover acceptance.

______________________________________________________________________

## Stage Plan

1. Baseline alignment.
1. Provider readiness.
1. Authority lock.
1. Runtime enforcement.
1. Docs governance.
1. Drift control.
1. Legacy erasure.
1. Operational closeout.

______________________________________________________________________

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

______________________________________________________________________

## Implementation Boundaries

- JetBrains and VSCode are both supported.
- YouTrack is optional through adapter integration.
- GitHub support remains optional for future open-source release paths.
- Enterprise default repository and workflow remain GitLab-first.

______________________________________________________________________

## Companion Documents

- [Archive: Enterprise Agentic Full Picture Blueprint](../ecosystem/archive/enterprise-agentic-full-picture-blueprint.md)
- [Toolchain Integration and Replacement Matrix](co-004-toolchain-integration-and-replacement-matrix.md)
- [Unattended Execution Full Roadmap](co-005-unattended-execution-full-roadmap.md)
- [Provider Readiness Boundary Productionization Plan](co-007-provider-readiness-boundary-productionization-plan.md)
- [Archive: Authority Lock GitLab Single-Master Plan](../ecosystem/archive/authority-lock-gitlab-single-master-plan.md)
- [Provider-Authority Acceptance Gate Catalog](co-008-provider-authority-acceptance-gate-catalog.md)
- [Cutover Stage Orchestration Protocol](co-009-cutover-stage-orchestration-protocol.md)
- [Operational Closeout Pilot Checklist And Dry-Run](co-011-operational-closeout-pilot-checklist-and-dry-run.md)

______________________________________________________________________

## Minimum Evidence Set

- Cutover decision and spec are published.
- Rollout checkpoints are captured for every stage.
- Gate logs are attached for each acceptance step.
- Cleanup report confirms no legacy residue.

______________________________________________________________________

## Exit Criteria

- The platform can continue execution across independent chats without losing context.
- New contributors can recover current stage and next action in less than 10 minutes.
- Policy checks prevent reintroduction of replaced paths or superseded control logic.
