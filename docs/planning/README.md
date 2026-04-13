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

______________________________________________________________________

## Documents

- [Cross-Dialog Continuity Protocol](cutover/co-002-cross-dialog-continuity-protocol.md): Session-boundary recovery contract for human plus multi-agent execution.
- [Execution Checkpoint Log Template](cutover/co-003-execution-checkpoint-log-template.md): Standardized checkpoint payload template for recoverable execution.

______________________________________________________________________

## Archive (Historical Planning Docs)

- [Archive: Enterprise Agentic Full Picture Blueprint](ecosystem/archive/enterprise-agentic-full-picture-blueprint.md): Historical full-picture blueprint.
- [Archive: Enterprise Agentic Master Execution Plan](ecosystem/archive/enterprise-agentic-master-execution-plan.md): Historical stream-level execution contract.
- [Archive: Authority Lock GitLab Single-Master Plan](ecosystem/archive/authority-lock-gitlab-single-master-plan.md): Historical `authority_lock` execution contract.
- [Archive: Information Architecture Canonicalization Plan](ecosystem/archive/information-architecture-canonicalization-plan.md): Historical topology and destructive cutover plan.
- [Archive: Ecosystem Plan (Monorepo + Extensions)](archive/eco-001-ecosystem-plan.md): Historical monorepo layout and extension panorama.
- [Archive: SSOT Alignment Checklist](archive/eco-002-ssot-alignment-checklist.md): Historical SSOT alignment baseline.
- [Archive: Closed-Loop Checklist (Ecosystem Completion)](archive/eco-003-closed-loop-checklist.md): Historical closed-loop completion checklist.
- [Archive: Architecture Map and Progress Ledger](archive/eco-004-architecture-map-and-progress-ledger.md): Historical architecture map and progress ledger.
- [Archive: IR Execution Plan (Pipeline + Query IR + Audit Envelope)](archive/ir-001-execution-plan.md): Historical IR execution plan.
- [Archive: Enterprise Agentic Platform Cutover Playbook](archive/co-001-enterprise-agentic-platform-cutover-playbook.md): Historical cutover playbook.
- [Archive: Toolchain Integration and Replacement Matrix](archive/co-004-toolchain-integration-and-replacement-matrix.md): Historical tool replacement matrix.
- [Archive: Unattended Execution Full Roadmap](archive/co-005-unattended-execution-full-roadmap.md): Historical unattended cutover roadmap.
- [Archive: Agentic Toolchain Runtime Stack](archive/co-006-agentic-toolchain-runtime-stack.md): Historical runtime substrate baseline.
- [Archive: Provider Readiness Boundary Productionization Plan](archive/co-007-provider-readiness-boundary-productionization-plan.md): Historical `provider_readiness` contract.
- [Archive: Provider-Authority Acceptance Gate Catalog](archive/co-008-provider-authority-acceptance-gate-catalog.md): Historical gate catalog.
- [Archive: Cutover Stage Orchestration Protocol](archive/co-009-cutover-stage-orchestration-protocol.md): Historical semantic stage runner contract.
- [Archive: OpenSpec Inventory and Cutover Matrix](archive/co-010-openspec-inventory-and-cutover-matrix.md): Historical inventory baseline.

______________________________________________________________________

## Related SSOT

- [Architecture Decision Records (ADR)](../adr/README.md)
- [Core Documents Index](../architecture/README.md)
- [Guides Index](../guides/README.md)
