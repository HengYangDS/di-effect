# Enterprise Cutover Planning

- **Last Updated**: 2026-03-19
- **Status**: Transitional (legacy batch under cleanup)
- **Owner**: Architecture Committee
- **Reference map**: [Planning Index](../README.md)

## Purpose

This section defines the documentation-first cutover contract for enterprise human plus multi-agent collaboration.

______________________________________________________________________

## Canonical Notice

This directory contains earlier-stage planning documents and currently includes partially historical tool naming.
For current execution contracts, use these authoritative sources first:

- [`docs/operations/blueprint/README.md`](../../operations/blueprint/README.md)
- [`docs/guides/reference/spec-workflow.md`](../../guides/reference/spec-workflow.md)
- [`docs/operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md`](../../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md)
  (active residue-erasure program and migration constraints)

Legacy terms found in this folder (for example `legacy task orchestrator`, `legacy parallel spec runner`, `legacy goal synthesis adapter`) are treated as:

- optional adapters only, never control-plane truth
- migration context only, not target-state architecture
- historical planning residue under cleanup, gated out of active control-plane surfaces

______________________________________________________________________

## Current Authority Mapping (Wave-2)

This table is the active mapping baseline for the current pruning wave.

| Legacy File Name                                       | Final Location in This Section                                                                                                                     | Current Authority                          | Final Status         |
| ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | -------------------- |
| `04-enterprise-agentic-full-picture-blueprint.md`      | [`../ecosystem/archive/enterprise-agentic-full-picture-blueprint.md`](../ecosystem/archive/enterprise-agentic-full-picture-blueprint.md)           | `docs/operations/blueprint/02`, `03`, `05` | Archived (Finalized) |
| `07-enterprise-agentic-master-execution-plan.md`       | [`../ecosystem/archive/enterprise-agentic-master-execution-plan.md`](../ecosystem/archive/enterprise-agentic-master-execution-plan.md)             | `docs/operations/blueprint/02`, `03`, `07` | Archived (Finalized) |
| `10-authority-lock-gitlab-single-master-plan.md`       | [`../ecosystem/archive/authority-lock-gitlab-single-master-plan.md`](../ecosystem/archive/authority-lock-gitlab-single-master-plan.md)             | `docs/operations/blueprint/02`, `03`, `12` | Archived (Finalized) |
| `13-information-architecture-canonicalization-plan.md` | [`../ecosystem/archive/information-architecture-canonicalization-plan.md`](../ecosystem/archive/information-architecture-canonicalization-plan.md) | `docs/operations/blueprint/01`, `02`, `08` | Archived (Finalized) |

The migration-window pointer files have been removed from `planning/02`; only archive copies remain.

______________________________________________________________________

## Documents

- Canonical single-entry master plan:

  - [Local-First Pluggable Architecture](../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)

- Required execution companions:

  - [Unattended Execution Full Roadmap](co-005-unattended-execution-full-roadmap.md)
  - [Cutover Stage Orchestration Protocol](co-009-cutover-stage-orchestration-protocol.md)
  - [Agentic Toolchain Runtime Stack](co-006-agentic-toolchain-runtime-stack.md)
  - [Archive: Information Architecture Canonicalization Plan](../ecosystem/archive/information-architecture-canonicalization-plan.md)

Full document set:

- [Enterprise Agentic Platform Cutover Playbook](co-001-enterprise-agentic-platform-cutover-playbook.md)
- [Cross-Dialog Continuity Protocol](co-002-cross-dialog-continuity-protocol.md)
- [Execution Checkpoint Log Template](co-003-execution-checkpoint-log-template.md)
- [Toolchain Integration and Replacement Matrix](co-004-toolchain-integration-and-replacement-matrix.md)
- [Unattended Execution Full Roadmap](co-005-unattended-execution-full-roadmap.md)
- [Agentic Toolchain Runtime Stack](co-006-agentic-toolchain-runtime-stack.md)
- [Provider Readiness Boundary Productionization Plan](co-007-provider-readiness-boundary-productionization-plan.md)
- [Provider-Authority Acceptance Gate Catalog](co-008-provider-authority-acceptance-gate-catalog.md)
- [Cutover Stage Orchestration Protocol](co-009-cutover-stage-orchestration-protocol.md)
- [OpenSpec Inventory and Cutover Matrix](co-010-openspec-inventory-and-cutover-matrix.md)
- [Operational Closeout Pilot Checklist And Dry-Run](co-011-operational-closeout-pilot-checklist-and-dry-run.md)

Archived full-content copies (finalized):

- [Archive: Master Execution Plan](../ecosystem/archive/enterprise-agentic-master-execution-plan.md)
- [Archive: Full Picture Blueprint](../ecosystem/archive/enterprise-agentic-full-picture-blueprint.md)
- [Archive: Authority Lock Single-Master Plan](../ecosystem/archive/authority-lock-gitlab-single-master-plan.md)
- [Archive: Information Architecture Canonicalization Plan](../ecosystem/archive/information-architecture-canonicalization-plan.md)
