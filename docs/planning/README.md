---
Status: stable
Date: 2026-04-14
---

# Planning Directory

- **Last Updated**: 2026-03-19
- **Status**: Active
- **Scope**: SSOT planning docs (ecosystem + alignment + closure + stage-based execution)
- **Reference map**: This document

## Migration Notice (2026-03-17)

Planning docs in this directory include both:

1. Historical control-plane planning baselines.
1. Current local-first decoupling target design.

Active governance note:

1. Historical runtime-brand terms are blocked in active control-plane surfaces by executable gates.
1. Mentions of older runtime brands in this planning tree are historical context only and must not
   be interpreted as current control-plane truth.

For control-plane default, tool-capability boundary, and residue-removal authority, use:

1. [Local-First Decoupling Blueprint README](../operations/blueprint/README.md)
1. [Repository Mechanism Landscape][ref-1]
1. [Local-First Pluggable Architecture][ref-2]
1. [Implementation Program And Residue Erasure][ref-3]
1. [Tool Capability Contract][ref-4]

When a statement in this planning directory conflicts with the blueprint set above, treat this
planning entry as historical and resolve in favor of the blueprint.

---

## Documents

- [Cross-Dialog Continuity Protocol][ref-5]: Session-boundary recovery contract for human plus
  multi-agent execution.
- [Execution Checkpoint Log Template][ref-6]: Standardized checkpoint payload template for
  recoverable execution.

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
[ref-3]: ../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-4]: ../operations/blueprint/bp-006-tool-capability-contract-openspec.md
[ref-5]: cutover/co-002-cross-dialog-continuity-protocol.md
[ref-6]: cutover/co-003-execution-checkpoint-log-template.md
[ref-7]: ecosystem/archive/enterprise-agentic-full-picture-blueprint.md
[ref-8]: ecosystem/archive/enterprise-agentic-master-execution-plan.md
[ref-9]: ecosystem/archive/authority-lock-gitlab-single-master-plan.md
