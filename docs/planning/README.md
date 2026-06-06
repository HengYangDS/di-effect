---
Status: stable
Date: 2026-06-06
---

# Planning Directory

- **Last Updated**: 2026-06-06
- **Status**: Active index; archived records are evidence only
- **Scope**: Current planning boundaries, live procedural planning surfaces, and historical plan
  records
- **Reference map**: This document

## Authority Rule

This directory is not a live roadmap queue. It routes three kinds of material:

1. Current procedural planning surfaces that are still used for recoverable execution.
1. Current boundary decisions that have not moved to a narrower operations, ADR, DEC, or OpenSpec
   surface.
1. Historical planning records retained for evidence and traceability.

Use these surfaces before planning files for current truth:

1. [OpenSpec change workflow](../../openspec/changes/README.md) and
   [OpenSpec specs](../../openspec/specs/README.md) for live behavior changes.
1. [ADR Index](../adr/adr-index.md) for durable architecture decisions.
1. [DEC Index](../dec/dec-index.md) for tooling and process decisions.
1. [Release Operations](../operations/release/README.md) and [CHANGELOG](../../CHANGELOG.md) for
   release status.
1. Package source and package README files for implemented module behavior.

When a statement in this planning directory conflicts with those surfaces, treat the planning entry
as historical unless the entry is listed under
[Current Planning Surfaces](#current-planning-surfaces).

## Current Planning Surfaces

- [Cross-Dialog Continuity Protocol][ref-5]: Session-boundary recovery contract for human plus
  multi-agent execution.
- [Execution Checkpoint Log Template][ref-6]: Standardized checkpoint payload template for
  recoverable execution.
- [Operational Closeout Pilot Checklist And Dry-Run][ref-22]: Transitional closeout checklist; its
  override section names the current implementation authorities.
- [Design-Prep Terminal Absorption][ref-23]: Current accounting boundary for the retired design-prep
  quarry.
- [Modern Tooling Replacement Matrix][ref-24]: Current pixi-backed host-env boundary and optional
  projection judgment.

## Blueprint Authority

For control-plane default, tool-capability boundary, and residue-removal authority, use:

1. [Local-First Decoupling Blueprint README](../operations/blueprint/README.md)
1. [Repository Mechanism Landscape][ref-1]
1. [Local-First Pluggable Architecture][ref-2]
1. [Implementation Program And Residue Erasure][ref-3]
1. [Tool Capability Contract][ref-4]
1. [Planning Boundary][ref-25]

Historical runtime-brand terms in archived planning records are migration context only. They must
not be interpreted as current control-plane truth.

---

## Archive (Historical Planning Docs)

- [Archive: Enterprise Agentic Full Picture Blueprint][ref-7]: Historical full-picture blueprint.
- [Archive: Enterprise Agentic Master Execution Plan][ref-8]: Historical stream-level execution
  contract.
- [Archive: Authority Lock GitLab Single-Master Plan][ref-9]: Historical `authority_lock` execution
  contract.
- [Archive: Information Architecture Canonicalization Plan][ref-10]: Historical topology and
  destructive cutover plan.
- [Archive: Ecosystem Plan (Monorepo + Extensions)](archive/eco-001-ecosystem-plan.md): Historical
  monorepo layout and extension panorama.
- [Archive: SSOT Alignment Checklist](archive/eco-002-ssot-alignment-checklist.md): Historical SSOT
  alignment baseline.
- [Archive: Closed-Loop Checklist (Ecosystem Completion)][ref-11]: Historical closed-loop completion
  checklist.
- [Archive: Architecture Map and Progress Ledger][ref-12]: Historical architecture map and progress
  ledger.
- [Archive: IR Execution Plan (Pipeline + Query IR + Audit Envelope)][ref-13]: Historical IR
  execution plan.
- [Archive: Enterprise Agentic Platform Cutover Playbook][ref-14]: Historical cutover playbook.
- [Archive: Toolchain Integration and Replacement Matrix][ref-15]: Historical tool replacement
  matrix.
- [Archive: Unattended Execution Full Roadmap][ref-16]: Historical unattended cutover roadmap.
- [Archive: Agentic Toolchain Runtime Stack][ref-17]: Historical runtime substrate baseline.
- [Archive: Provider Readiness Boundary Productionization Plan][ref-18]: Historical
  `provider_readiness` contract.
- [Archive: Provider-Authority Acceptance Gate Catalog][ref-19]: Historical gate catalog.
- [Archive: Cutover Stage Orchestration Protocol][ref-20]: Historical semantic stage runner
  contract.
- [Archive: OpenSpec Inventory and Cutover Matrix][ref-21]: Historical inventory baseline.
- [Archive: Ecosystem Plan Appendix](archive/eco-005-ecosystem-plan-appendix.md): Historical
  completion and stage appendix for the archived ecosystem plan.
- [Archive: Documentation System Next Steps Roadmap](archive/next-steps-roadmap.md): Historical
  documentation roadmap snapshot; not current work direction.
- [Archive: Next Steps Roadmap Appendix](archive/next-steps-roadmap-appendix.md): Historical
  documentation roadmap appendix.

---

## Related SSOT

- [Architecture Decision Records (ADR)](../adr/README.md)
- [Core Documents Index](../architecture/README.md)
- [Guides Index](../guides/README.md)

[ref-1]: ../operations/blueprint/bp-001-repository-mechanism-landscape.md
[ref-10]: ecosystem/archive/information-architecture-canonicalization-plan.md
[ref-11]: archive/eco-003-closed-loop-checklist.md
[ref-12]: archive/eco-004-architecture-map-and-progress-ledger.md
[ref-13]: archive/ir-001-execution-plan.md
[ref-14]: archive/co-001-enterprise-agentic-platform-cutover-playbook.md
[ref-15]: archive/co-004-toolchain-integration-and-replacement-matrix.md
[ref-16]: archive/co-005-unattended-execution-full-roadmap.md
[ref-17]: archive/co-006-agentic-toolchain-runtime-stack.md
[ref-18]: archive/co-007-provider-readiness-boundary-productionization-plan.md
[ref-19]: archive/co-008-provider-authority-acceptance-gate-catalog.md
[ref-2]: ../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-20]: archive/co-009-cutover-stage-orchestration-protocol.md
[ref-21]: archive/co-010-openspec-inventory-and-cutover-matrix.md
[ref-22]: cutover/co-011-operational-closeout-pilot-checklist-and-dry-run.md
[ref-23]: design-prep/terminal-absorption.md
[ref-24]: ecosystem/eco-006-modern-tooling-replacement-matrix.md
[ref-25]: ../architecture/planning-boundary.md
[ref-3]: ../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-4]: ../operations/blueprint/bp-006-tool-capability-contract-openspec.md
[ref-5]: cutover/co-002-cross-dialog-continuity-protocol.md
[ref-6]: cutover/co-003-execution-checkpoint-log-template.md
[ref-7]: ecosystem/archive/enterprise-agentic-full-picture-blueprint.md
[ref-8]: ecosystem/archive/enterprise-agentic-master-execution-plan.md
[ref-9]: ecosystem/archive/authority-lock-gitlab-single-master-plan.md
