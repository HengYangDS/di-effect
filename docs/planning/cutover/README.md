# Enterprise Cutover Planning

- **Last Updated**: 2026-03-19
- **Status**: Transitional (legacy batch under cleanup)
- **Owner**: Architecture Committee
- **Reference map**: [Planning Index](../README.md)

---

## Purpose

This section defines the documentation-first cutover contract for enterprise human plus multi-agent collaboration.

---

## Canonical Notice

This directory contains earlier-stage planning documents and currently includes partially historical tool naming.
For current execution contracts, use these authoritative sources first:

- `docs/operations/blueprint/`
- `docs/guides/reference/spec-workflow.md`
- `docs/guides/reference/legacy-control-plane-unified-baseline.md` (deprecation boundary and migration constraints)

Legacy terms found in this folder (for example `legacy task orchestrator`, `legacy parallel spec runner`, `legacy goal synthesis adapter`) are treated as:

- optional adapters only, never control-plane truth
- migration context only, not target-state architecture
- historical planning residue under cleanup, gated out of active control-plane surfaces

---

## Current Authority Mapping (Wave-2)

This table is the active mapping baseline for the current pruning wave.

| Legacy File Name                                       | Final Location in This Section                                          | Current Authority                                      | Final Status         |
| ------------------------------------------------------ | ----------------------------------------------------------------------- | ------------------------------------------------------ | -------------------- |
| `04-enterprise-agentic-full-picture-blueprint.md`      | `../00/archive/04-enterprise-agentic-full-picture-blueprint.md`      | `docs/operations/blueprint/02`, `03`, `05` | Archived (Finalized) |
| `07-enterprise-agentic-master-execution-plan.md`       | `../00/archive/07-enterprise-agentic-master-execution-plan.md`       | `docs/operations/blueprint/02`, `03`, `07` | Archived (Finalized) |
| `10-authority-lock-gitlab-single-master-plan.md`       | `../00/archive/10-authority-lock-gitlab-single-master-plan.md`       | `docs/operations/blueprint/02`, `03`, `12` | Archived (Finalized) |
| `13-information-architecture-canonicalization-plan.md` | `../00/archive/13-information-architecture-canonicalization-plan.md` | `docs/operations/blueprint/01`, `02`, `08` | Archived (Finalized) |

The migration-window pointer files have been removed from `planning/02`; only archive copies remain.

---

## Documents

- Canonical single-entry master plan:
  - [Target End State Perfect Design](../../../operations/blueprint/02-target-end-state-perfect-design.md)
- Required execution companions:
  - [Unattended Execution Full Roadmap](06-unattended-execution-full-roadmap.md)
  - [Cutover Stage Orchestration Protocol](12-cutover-stage-orchestration-protocol.md)
  - [Agentic Toolchain Runtime Stack](08-agentic-toolchain-runtime-stack.md)
  - [Archive: Information Architecture Canonicalization Plan](../00/archive/13-information-architecture-canonicalization-plan.md)

Full document set:

- [Enterprise Agentic Platform Cutover Playbook](01-enterprise-agentic-platform-cutover-playbook.md)
- [Cross-Dialog Continuity Protocol](02-cross-dialog-continuity-protocol.md)
- [Execution Checkpoint Log Template](03-execution-checkpoint-log-template.md)
- [Toolchain Integration and Replacement Matrix](05-toolchain-integration-and-replacement-matrix.md)
- [Unattended Execution Full Roadmap](06-unattended-execution-full-roadmap.md)
- [Agentic Toolchain Runtime Stack](08-agentic-toolchain-runtime-stack.md)
- [Provider Readiness Boundary Productionization Plan](09-provider-readiness-boundary-productionization-plan.md)
- [Provider-Authority Acceptance Gate Catalog](11-provider-authority-acceptance-gate-catalog.md)
- [Cutover Stage Orchestration Protocol](12-cutover-stage-orchestration-protocol.md)
- [OpenSpec Inventory and Cutover Matrix](14-openspec-inventory-and-cutover-matrix.md)
- [Operational Closeout Pilot Checklist And Dry-Run](15-operational-closeout-pilot-checklist-and-dry-run.md)

Archived full-content copies (finalized):

- [Archive: Master Execution Plan](../00/archive/07-enterprise-agentic-master-execution-plan.md)
- [Archive: Full Picture Blueprint](../00/archive/04-enterprise-agentic-full-picture-blueprint.md)
- [Archive: Authority Lock Single-Master Plan](../00/archive/10-authority-lock-gitlab-single-master-plan.md)
- [Archive: Information Architecture Canonicalization Plan](../00/archive/13-information-architecture-canonicalization-plan.md)
