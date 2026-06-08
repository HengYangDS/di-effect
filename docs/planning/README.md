---
Status: stable
Date: 2026-06-06
---

# Planning Directory

- **Last Updated**: 2026-06-09
- **Status**: Active transition index; planning records are historical evidence unless routed to a
  current owning domain
- **Scope**: Current authority routing and historical planning evidence
- **Reference map**: This document

## Authority Rule

Planning is a sediment layer, not durable truth by itself. Rough ideas may start here, but current
authority must move to the narrowest owning domain once the role is known:

1. behavior changes belong in OpenSpec;
1. durable architecture or process choices belong in ADR or DEC;
1. executable runbooks and recovery contracts belong in operations;
1. stable user or maintainer references belong in guides; and
1. superseded or completed plans remain under `planning/archive/` as evidence only.

Use these surfaces before planning files for current truth:

1. [OpenSpec change workflow](../../openspec/changes/README.md) and
   [OpenSpec specs](../../openspec/specs/README.md) for live behavior changes.
1. [ADR Index](../decisions/adr/adr-index.md) for durable architecture decisions.
1. [DEC Index](../decisions/dec/dec-index.md) for tooling and process decisions.
1. [Operations Blueprint](../operations/blueprint/README.md) and operations runbooks for execution
   contracts.
1. [Reference Guides](../guides/reference/README.md) for stable maintainer reference.
1. [Release Operations](../operations/release/README.md) and [CHANGELOG](../../CHANGELOG.md) for
   release status.
1. Package source and package README files for implemented module behavior.

When a statement in this planning directory conflicts with those surfaces, the owning domain wins.

## Promotion And Retirement Loop

Planning exists to hold unresolved transition shape, not to preserve a parallel roadmap after the
owner is known.

1. Capture the rough plan only while the subject, owner, or proof route is still unclear.
1. Extract accepted behavior into OpenSpec, durable choices into ADR/DEC, repeated procedures into
   guides or operations, and implementation facts into package-local docs or tests.
1. Update this index to point at the new owner surface.
1. Move or keep the old plan under `planning/archive/` as evidence only.

An active planning document is justified only when it still performs routing for an unresolved
transition. A completed, superseded, or owner-extracted plan belongs in archive.

## Current Owning Domains

- [Cross-Dialog Continuity Protocol][planning-ops-continuity-protocol]: Session-boundary recovery
  contract for human plus multi-agent execution.
- [Execution Checkpoint Log Template][planning-ops-checkpoint-template]: Standardized checkpoint
  payload for recoverable execution.
- [Operational Closeout Pilot Checklist And Dry-Run][planning-ops-closeout-pilot]: Transitional
  closeout checklist; its override section names the current implementation authorities.
- [Design-Prep Terminal Absorption][planning-ops-design-prep-absorption]: Current accounting
  boundary for the retired design-prep quarry.
- [Modern Tooling Replacement Matrix][guide-modern-tooling-matrix]: Current pixi-backed host-env
  boundary and optional projection judgment.

## Blueprint Authority

For control-plane default, tool-capability boundary, and residue-removal authority, use:

1. [Local-First Decoupling Blueprint README](../operations/blueprint/README.md)
1. [Repository Mechanism Landscape][planning-ops-mechanism-landscape]
1. [Local-First Pluggable Architecture][planning-ops-local-first-architecture]
1. [Implementation Program And Residue Erasure][planning-ops-implementation-program]
1. [Tool Capability Contract][planning-ops-tool-capability-contract]
1. [Planning Boundary][planning-architecture-planning-boundary]

Historical runtime-brand terms in archived planning records are migration context only. They must
not be interpreted as current control-plane truth.

---

## Archive (Historical Planning Docs)

Archive entries are searchable memory, not a backlog and not current authority. The list below is a
curated navigation map for high-value historical packets; the registry and generated catalog own the
complete inventory.

- [Archive: Enterprise Cutover Planning Index][planning-co-000-enterprise-cutover-planning-index]:
  Historical transitional index.
- [Archive: Enterprise Agentic Full Picture Blueprint][planning-archive-full-picture-blueprint]:
  Historical full-picture blueprint.
- [Archive: Enterprise Agentic Master Execution Plan][planning-archive-master-execution-plan]:
  Historical stream-level execution contract.
- [Archive: Authority Lock GitLab Single-Master Plan][planning-archive-authority-lock-plan]:
  Historical `authority_lock` execution contract.
- [Archive: Information Architecture Canonicalization Plan][planning-archive-ia-plan]: Historical
  topology and destructive cutover plan.
- [Archive: Ecosystem Plan (Monorepo + Extensions)][planning-archive-ecosystem-plan]: Historical
  monorepo layout and extension panorama.
- [Archive: SSOT Alignment Checklist][planning-archive-ssot-alignment-checklist]: Historical SSOT
  alignment baseline.
- [Archive: Closed-Loop Checklist (Ecosystem Completion)][planning-archive-closed-loop-checklist]:
  Historical closed-loop completion checklist.
- [Archive: Architecture Map and Progress Ledger][planning-archive-architecture-ledger]: Historical
  architecture map and progress ledger.
- [Archive: IR Execution Plan (Pipeline + Query IR + Audit
  Envelope)][planning-archive-ir-execution-plan]:
  Historical IR execution plan.
- [Archive: Enterprise Agentic Platform Cutover Playbook][planning-archive-cutover-playbook]:
  Historical cutover playbook.
- [Archive: Toolchain Integration and Replacement Matrix][planning-archive-toolchain-matrix]:
  Historical tool replacement matrix.
- [Archive: Unattended Execution Full Roadmap][planning-archive-unattended-roadmap]: Historical
  unattended cutover roadmap.
- [Archive: Agentic Toolchain Runtime Stack][planning-archive-runtime-stack]: Historical runtime
  substrate baseline.
- [Archive: Provider Readiness Boundary Productionization
  Plan][planning-archive-provider-readiness]:
  Historical `provider_readiness` contract.
- [Archive: Provider-Authority Acceptance Gate Catalog][planning-archive-provider-gate-catalog]:
  Historical gate catalog.
- [Archive: Cutover Stage Orchestration Protocol][planning-archive-stage-orchestration]: Historical
  semantic stage runner contract.
- [Archive: OpenSpec Inventory and Cutover Matrix][planning-archive-openspec-matrix]: Historical
  inventory baseline.
- [Archive: Ecosystem Plan Appendix][planning-archive-ecosystem-plan-appendix]: Historical
  completion and stage appendix for the archived ecosystem plan.
- [Archive: Documentation System Next Steps
  Roadmap](archive/documentation/doc-001-documentation-system-next-steps-roadmap.md):
  Historical documentation roadmap snapshot; not current work direction.
- [Archive: Next Steps Roadmap
  Appendix](archive/documentation/doc-002-next-steps-roadmap-appendix.md):
  Historical documentation roadmap appendix.

---

## Related SSOT

- [Architecture Decision Records (ADR)](../decisions/adr/README.md)
- [Core Documents Index](../architecture/README.md)
- [Guides Index](../guides/README.md)

[guide-modern-tooling-matrix]: ../guides/reference/modern-tooling-replacement-matrix.md
[planning-architecture-planning-boundary]: ../architecture/planning-boundary.md
[planning-archive-architecture-ledger]: archive/ecosystem/eco-004-architecture-map-and-progress-ledger.md
[planning-archive-authority-lock-plan]: archive/cutover/co-011-authority-lock-gitlab-single-master-plan.md
[planning-archive-closed-loop-checklist]: archive/ecosystem/eco-003-closed-loop-checklist.md
[planning-archive-cutover-playbook]: archive/cutover/co-001-enterprise-agentic-platform-cutover-playbook.md
[planning-archive-ecosystem-plan]: archive/ecosystem/eco-001-ecosystem-plan.md
[planning-archive-ecosystem-plan-appendix]: archive/ecosystem/eco-005-ecosystem-plan-appendix.md
[planning-archive-full-picture-blueprint]: archive/cutover/co-002-enterprise-agentic-full-picture-blueprint.md
[planning-archive-ia-plan]: archive/information-architecture/ia-001-information-architecture-canonicalization-plan.md
[planning-archive-ir-execution-plan]: archive/ir-execution/ir-001-execution-plan.md
[planning-archive-master-execution-plan]: archive/cutover/co-003-enterprise-agentic-master-execution-plan.md
[planning-archive-openspec-matrix]: archive/cutover/co-010-openspec-inventory-and-cutover-matrix.md
[planning-archive-provider-gate-catalog]: archive/cutover/co-008-provider-authority-acceptance-gate-catalog.md
[planning-archive-provider-readiness]: archive/cutover/co-007-provider-readiness-boundary-productionization-plan.md
[planning-archive-runtime-stack]: archive/cutover/co-006-agentic-toolchain-runtime-stack.md
[planning-archive-ssot-alignment-checklist]: archive/ecosystem/eco-002-ssot-alignment-checklist.md
[planning-archive-stage-orchestration]: archive/cutover/co-009-cutover-stage-orchestration-protocol.md
[planning-archive-toolchain-matrix]: archive/cutover/co-004-toolchain-integration-and-replacement-matrix.md
[planning-archive-unattended-roadmap]: archive/cutover/co-005-unattended-execution-full-roadmap.md
[planning-co-000-enterprise-cutover-planning-index]: archive/cutover/co-000-enterprise-cutover-planning-index.md
[planning-ops-checkpoint-template]: ../operations/continuity/execution-checkpoint-log-template.md
[planning-ops-closeout-pilot]: ../operations/closeout/operational-closeout-pilot-checklist-and-dry-run.md
[planning-ops-continuity-protocol]: ../operations/continuity/cross-dialog-continuity-protocol.md
[planning-ops-design-prep-absorption]: ../operations/closeout/design-prep-terminal-absorption.md
[planning-ops-implementation-program]: ../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[planning-ops-local-first-architecture]: ../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[planning-ops-mechanism-landscape]: ../operations/blueprint/bp-001-repository-mechanism-landscape.md
[planning-ops-tool-capability-contract]: ../operations/blueprint/bp-006-tool-capability-contract-openspec.md
