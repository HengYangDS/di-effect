# Planning Directory

- **Last Updated**: 2026-03-19
- **Status**: Active
- **Scope**: SSOT planning docs (ecosystem + alignment + closure + stage-based execution)
- **Reference map**: This document

## Migration Notice (2026-03-17)

Planning docs in this directory include both:

1. Historical legacy control-plane planning baselines.
1. Current local-first decoupling target design.

Active governance note:

1. Legacy runtime brand terms are blocked in active control-plane surfaces by executable gates.
1. Mentions of legacy runtime brands in this planning tree are historical context only and must not be interpreted as current control-plane truth.

For control-plane default, tool-capability boundary, and legacy-removal authority, use:

1. [Local-First Decoupling Blueprint README](../operations/blueprint/README.md)
1. [Repository Mechanism Landscape](../operations/blueprint/bp-001-repository-mechanism-landscape.md)
1. [Local-First Pluggable Architecture](../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
1. [Implementation Program And Legacy Erasure](../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)
1. [Tool Capability Contract](../operations/blueprint/bp-006-tool-capability-contract-openspec.md)

When a statement in this planning directory conflicts with the blueprint set above, treat this
planning entry as historical and resolve in favor of the blueprint.

---

## Documents

- [Ecosystem Plan (Monorepo + Extensions)](ecosystem/eco-001-ecosystem-plan.md): Monorepo layout, core boundary, extension panorama.
- [SSOT Alignment Checklist](ecosystem/eco-002-ssot-alignment-checklist.md): SSOT baseline and code alignment checklist.
- [Closed-Loop Checklist (Ecosystem Completion)](ecosystem/eco-003-closed-loop-checklist.md): Closed-loop completion checklist and boundaries.
- [Architecture Map and Progress Ledger](ecosystem/eco-004-architecture-map-and-progress-ledger.md): Full-picture architecture map and progress ledger.
- [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](ir/ir-001-execution-plan.md): IR foundation execution plan and migration stages.
- [Enterprise Agentic Platform Cutover Playbook](cutover/co-001-enterprise-agentic-platform-cutover-playbook.md): End-to-end Docker-first and GitLab-first cutover plan.
- [Cross-Dialog Continuity Protocol](cutover/co-002-cross-dialog-continuity-protocol.md): Session-boundary recovery contract for human plus multi-agent execution.
- [Execution Checkpoint Log Template](cutover/co-003-execution-checkpoint-log-template.md): Standardized checkpoint payload template for recoverable execution.
- [Archive: Enterprise Agentic Full Picture Blueprint](ecosystem/archive/enterprise-agentic-full-picture-blueprint.md): Historical full-picture blueprint retained only in archive.
- [Toolchain Integration and Replacement Matrix](cutover/co-004-toolchain-integration-and-replacement-matrix.md): Primary tool ownership and replacement triggers to avoid wheel reinvention.
- [Unattended Execution Full Roadmap](cutover/co-005-unattended-execution-full-roadmap.md): End-to-end stage ledger and command baseline for unattended full cutover.
- [Archive: Enterprise Agentic Master Execution Plan](ecosystem/archive/enterprise-agentic-master-execution-plan.md): Historical stream-level execution contract retained only in archive.
- [Agentic Toolchain Runtime Stack](cutover/co-006-agentic-toolchain-runtime-stack.md): Historical runtime substrate baseline that still includes legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter transitional components.
- [Provider Readiness Boundary Productionization Plan](cutover/co-007-provider-readiness-boundary-productionization-plan.md): Execution contract for the `provider_readiness` stage.
- [Archive: Authority Lock GitLab Single-Master Plan](ecosystem/archive/authority-lock-gitlab-single-master-plan.md): Historical `authority_lock` execution contract retained only in archive.
- [Provider-Authority Acceptance Gate Catalog](cutover/co-008-provider-authority-acceptance-gate-catalog.md): Unified gate catalog for provider and authority stages.
- [Cutover Stage Orchestration Protocol](cutover/co-009-cutover-stage-orchestration-protocol.md): Unattended semantic stage runner contract.
- [Archive: Information Architecture Canonicalization Plan](ecosystem/archive/information-architecture-canonicalization-plan.md): Historical topology and destructive cutover plan retained only in archive.
- [OpenSpec Inventory and Cutover Matrix](cutover/co-010-openspec-inventory-and-cutover-matrix.md): Historical inventory baseline; apply with `bp-006-tool-capability-contract-openspec.md` for current tool-boundary interpretation.

---

## Related SSOT

- [Architecture Decision Records (ADR)](../adr/README.md)
- [Core Documents Index](../architecture/README.md)
- [Guides Index](../guides/README.md)
