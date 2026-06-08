---
Status: stable
Date: 2026-04-14
---

# Enterprise Cutover Planning

- **Last Updated**: 2026-03-19
- **Status**: Archived historical transition index
- **Owner**: Architecture Committee
- **Reference map**: [Planning Index](../../README.md)

## Purpose

This section defines the documentation-first cutover contract for enterprise human plus multi-agent
collaboration.

---

## Canonical Notice

This directory contains earlier-stage planning documents and includes partially historical tool
naming. For current execution contracts, use these authoritative sources first:

- [`docs/operations/blueprint/README.md`](../../../operations/blueprint/README.md)
- [`docs/guides/reference/spec-workflow.md`](../../../guides/reference/spec-workflow.md)
- [`docs/operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md`][ref-1] (active
  residue-erasure program and migration constraints)

Historical runtime-brand terms found in this folder are treated as:

- optional adapters only, never control-plane truth
- migration context only, not target-state architecture
- historical planning residue under cleanup, gated out of active control-plane surfaces

---

## Historical Authority Mapping (Wave-2)

This table records the completed pruning wave for legacy `planning/02` topics.

| Historical File Name                                                                   | Final Location in This Section                                                                                                                                                 | Current Authority                          | Final Status         |
| -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------ | -------------------- |
| `co-002-enterprise-agentic-full-picture-blueprint.md`                                  | [`co-002-enterprise-agentic-full-picture-blueprint.md`](co-002-enterprise-agentic-full-picture-blueprint.md)                                                                   | `docs/operations/blueprint/02`, `03`, `05` | Archived (Finalized) |
| `co-003-enterprise-agentic-master-execution-plan.md`                                   | [`co-003-enterprise-agentic-master-execution-plan.md`](co-003-enterprise-agentic-master-execution-plan.md)                                                                     | `docs/operations/blueprint/02`, `03`, `07` | Archived (Finalized) |
| `co-011-authority-lock-gitlab-single-master-plan.md`                                   | [`co-011-authority-lock-gitlab-single-master-plan.md`](co-011-authority-lock-gitlab-single-master-plan.md)                                                                     | `docs/operations/blueprint/02`, `03`, `12` | Archived (Finalized) |
| `../information-architecture/ia-001-information-architecture-canonicalization-plan.md` | [`../information-architecture/ia-001-information-architecture-canonicalization-plan.md`](../information-architecture/ia-001-information-architecture-canonicalization-plan.md) | `docs/operations/blueprint/01`, `02`, `08` | Archived (Finalized) |

The migration-window pointer files have been removed from legacy `planning/02`; only archive copies
remain.

---

## Documents

- Canonical single-entry master plan:

  - [Local-First Pluggable Architecture][ref-2]

- Required execution companions:

  - [Unattended Execution Full Roadmap][ref-3]
  - [Cutover Stage Orchestration Protocol][ref-4]
  - [Agentic Toolchain Runtime Stack][ref-5]
  - [Archive: Information Architecture Canonicalization Plan][ref-6]

Tracked local document set:

- [Enterprise Agentic Platform Cutover Playbook][ref-7]
- [Cross-Dialog Continuity
  Protocol](../../../operations/continuity/cross-dialog-continuity-protocol.md)
- [Execution Checkpoint Log
  Template](../../../operations/continuity/execution-checkpoint-log-template.md)
- [Toolchain Integration and Replacement Matrix][ref-8]
- [Unattended Execution Full Roadmap][ref-9]
- [Agentic Toolchain Runtime Stack][ref-10]
- [Provider Readiness Boundary Productionization Plan][ref-11]
- [Provider-Authority Acceptance Gate Catalog][ref-12]
- [Cutover Stage Orchestration Protocol][ref-13]
- [OpenSpec Inventory and Cutover Matrix][ref-14]
- [Operational Closeout Pilot Checklist And Dry-Run][ref-15]

Retired pointer set:

- `co-001-enterprise-agentic-platform-cutover-playbook.md`
- `co-004-toolchain-integration-and-replacement-matrix.md`
- `co-005-unattended-execution-full-roadmap.md`
- `co-006-agentic-toolchain-runtime-stack.md`
- `co-007-provider-readiness-boundary-productionization-plan.md`
- `co-008-provider-authority-acceptance-gate-catalog.md`
- `co-009-cutover-stage-orchestration-protocol.md`
- `co-010-openspec-inventory-and-cutover-matrix.md`

Use the current authority mapping and blueprint sources above instead of the retired pointer set.

Archived full-content copies (finalized):

- [Archive: Master Execution Plan][ref-16]
- [Archive: Full Picture Blueprint][ref-17]
- [Archive: Authority Lock Single-Master Plan][ref-18]
- [Archive: Information Architecture Canonicalization Plan][ref-19]

[ref-1]: ../../../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md
[ref-10]: co-006-agentic-toolchain-runtime-stack.md
[ref-11]: co-007-provider-readiness-boundary-productionization-plan.md
[ref-12]: co-008-provider-authority-acceptance-gate-catalog.md
[ref-13]: co-009-cutover-stage-orchestration-protocol.md
[ref-14]: co-010-openspec-inventory-and-cutover-matrix.md
[ref-15]: ../../../operations/closeout/operational-closeout-pilot-checklist-and-dry-run.md
[ref-16]: co-003-enterprise-agentic-master-execution-plan.md
[ref-17]: co-002-enterprise-agentic-full-picture-blueprint.md
[ref-18]: co-011-authority-lock-gitlab-single-master-plan.md
[ref-19]: ../information-architecture/ia-001-information-architecture-canonicalization-plan.md
[ref-2]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-3]: co-005-unattended-execution-full-roadmap.md
[ref-4]: co-009-cutover-stage-orchestration-protocol.md
[ref-5]: co-006-agentic-toolchain-runtime-stack.md
[ref-6]: ../information-architecture/ia-001-information-architecture-canonicalization-plan.md
[ref-7]: co-001-enterprise-agentic-platform-cutover-playbook.md
[ref-8]: co-004-toolchain-integration-and-replacement-matrix.md
[ref-9]: co-005-unattended-execution-full-roadmap.md
