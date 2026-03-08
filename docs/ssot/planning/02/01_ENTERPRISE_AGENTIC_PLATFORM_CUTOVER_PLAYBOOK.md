# Enterprise Agentic Platform Cutover Playbook

- **Status**: Active
- **Last Updated**: 2026-03-08
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define the complete implementation route for a Docker-first, GitLab-first, IDE-agnostic operating
model for human plus multi-agent collaboration.

---

## Design Invariants

- One task source of truth: GitLab.
- One spec source of truth: OpenSpec.
- One runtime truth: Docker-first execution path.
- One recovery contract: checkpoint and handoff protocol.
- No compatibility residue after cutover acceptance.

---

## Phase Plan

1. Baseline and freeze.
1. Provider boundary and task control cutover.
1. OpenSpec path convergence.
1. Docs IA and governance hardening.
1. Docker-first runtime lock.
1. Legacy sentinel and final cleanup.
1. Human plus multi-agent production go-live.

---

## Deliverables By Phase

| Phase | Deliverables                                      | Acceptance Gate                     |
| ----- | ------------------------------------------------- | ----------------------------------- |
| 0     | Baseline inventory, migration manifest, owner map | Manifest approved                   |
| 1     | `WorkProvider` contract, GitLab provider default  | All task flows resolve via provider |
| 2     | Unified OpenSpec paths and references             | Legacy OpenSpec paths removed       |
| 3     | Diataxis-aligned docs and hard contracts          | Docs checks fail on violations      |
| 4     | Docker-only policy/release runtime                | CI and runbooks use Docker only     |
| 5     | Legacy sentinel checks and cleanup report         | No banned path or term remains      |
| 6     | Production operating playbook and role model      | Two pilot epics finish end-to-end   |

---

## Implementation Boundaries

- JetBrains and VSCode are both supported.
- YouTrack is optional through adapter integration.
- GitHub support remains optional for future open-source release paths.
- Enterprise default repository and workflow remain GitLab-first.

---

## Companion Documents

- [Enterprise Agentic Full Picture Blueprint](04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md)
- [Toolchain Integration and Replacement Matrix](05_TOOLCHAIN_INTEGRATION_AND_REPLACEMENT_MATRIX.md)
- [Unattended Execution Full Roadmap](06_UNATTENDED_EXECUTION_FULL_ROADMAP.md)
- [P1 Provider Boundary Productionization Plan](07_P1_PROVIDER_BOUNDARY_PRODUCTIONIZATION_PLAN.md)
- [P2 GitLab-First Control Plane Lock Plan](08_P2_GITLAB_FIRST_CONTROL_PLANE_LOCK_PLAN.md)
- [P1/P2 Acceptance Gate Catalog](09_P1_P2_ACCEPTANCE_GATE_CATALOG.md)
- [P0-P7 Autonomous Orchestration Protocol](10_P0_P7_AUTONOMOUS_ORCHESTRATION_PROTOCOL.md)

---

## Minimum Evidence Set

- Cutover decision and spec are published.
- Rollout checkpoints are captured for every phase.
- Gate logs are attached for each acceptance step.
- Cleanup report confirms no legacy residue.

---

## Exit Criteria

- The platform can continue execution across independent chats without losing context.
- New contributors can recover current phase and next action in less than 10 minutes.
- Policy checks prevent reintroduction of replaced paths or superseded control logic.
