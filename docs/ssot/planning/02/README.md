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

- `docs/local-first-decoupling-blueprint/`
- `docs/ssot/guides/reference/12_SPEC_WORKFLOW.md`
- `docs/ssot/guides/reference/15_LEGACY_CONTROL_PLANE_UNIFIED_BASELINE.md` (deprecation boundary and migration constraints)

Legacy terms found in this folder (for example `legacy task orchestrator`, `legacy parallel spec runner`, `legacy goal synthesis adapter`) are treated as:

- optional adapters only, never control-plane truth
- migration context only, not target-state architecture
- historical planning residue under cleanup, gated out of active control-plane surfaces

---

## Current Authority Mapping (Wave-2)

This table is the active mapping baseline for the current pruning wave.

| Legacy File Name                                       | Final Location in This Section                                          | Current Authority                                      | Final Status         |
| ------------------------------------------------------ | ----------------------------------------------------------------------- | ------------------------------------------------------ | -------------------- |
| `04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md`      | `../00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md`      | `docs/local-first-decoupling-blueprint/02`, `03`, `05` | Archived (Finalized) |
| `07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`       | `../00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`       | `docs/local-first-decoupling-blueprint/02`, `03`, `07` | Archived (Finalized) |
| `10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md`       | `../00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md`       | `docs/local-first-decoupling-blueprint/02`, `03`, `12` | Archived (Finalized) |
| `13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md` | `../00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md` | `docs/local-first-decoupling-blueprint/01`, `02`, `08` | Archived (Finalized) |

The migration-window pointer files have been removed from `planning/02`; only archive copies remain.

---

## Documents

- Canonical single-entry master plan:
  - [Target End State Perfect Design](../../../local-first-decoupling-blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md)
- Required execution companions:
  - [Unattended Execution Full Roadmap](06_UNATTENDED_EXECUTION_FULL_ROADMAP.md)
  - [Cutover Stage Orchestration Protocol](12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md)
  - [Agentic Toolchain Runtime Stack](08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md)
  - [Archive: Information Architecture Canonicalization Plan](../00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md)

Full document set:

- [Enterprise Agentic Platform Cutover Playbook](01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md)
- [Cross-Dialog Continuity Protocol](02_CROSS_DIALOG_CONTINUITY_PROTOCOL.md)
- [Execution Checkpoint Log Template](03_EXECUTION_CHECKPOINT_LOG_TEMPLATE.md)
- [Toolchain Integration and Replacement Matrix](05_TOOLCHAIN_INTEGRATION_AND_REPLACEMENT_MATRIX.md)
- [Unattended Execution Full Roadmap](06_UNATTENDED_EXECUTION_FULL_ROADMAP.md)
- [Agentic Toolchain Runtime Stack](08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md)
- [Provider Readiness Boundary Productionization Plan](09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md)
- [Provider-Authority Acceptance Gate Catalog](11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md)
- [Cutover Stage Orchestration Protocol](12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md)
- [OpenSpec Inventory and Cutover Matrix](14_OPENSPEC_INVENTORY_AND_CUTOVER_MATRIX.md)
- [Operational Closeout Pilot Checklist And Dry-Run](15_OPERATIONAL_CLOSEOUT_PILOT_CHECKLIST_AND_DRY_RUN.md)

Archived full-content copies (finalized):

- [Archive: Master Execution Plan](../00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md)
- [Archive: Full Picture Blueprint](../00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md)
- [Archive: Authority Lock Single-Master Plan](../00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md)
- [Archive: Information Architecture Canonicalization Plan](../00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md)
