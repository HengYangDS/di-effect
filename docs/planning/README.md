# Planning Directory

- **Last Updated**: 2026-03-19
- **Status**: Active
- **Scope**: SSOT planning docs (ecosystem + alignment + closure + stage-based execution)
- **Reference map**: This document

---

## Migration Notice (2026-03-17)

Planning docs in this directory include both:

1. Historical legacy control-plane planning baselines.
1. Current local-first decoupling target design.

Active governance note:

1. Legacy runtime brand terms are blocked in active control-plane surfaces by executable gates.
1. Mentions of legacy runtime brands in this planning tree are historical context only and must not be interpreted as current control-plane truth.

For control-plane default, tool-capability boundary, and legacy-removal authority, use:

1. [Local-First Decoupling Blueprint README](../../operations/blueprint/README.md)
1. [Current State Full Picture](../../operations/blueprint/01-current-state-full-picture-plain-language.md)
1. [Target End State Perfect Design](../../operations/blueprint/02-target-end-state-perfect-design.md)
1. [Implementation Program And Legacy Erasure](../../operations/blueprint/03-implementation-program-and-legacy-erasure.md)
1. [Tool Capability Contract](../../operations/blueprint/05-tool-capability-contract-openspec.md)

When a statement in this planning directory conflicts with the blueprint set above, treat this
planning entry as historical and resolve in favor of the blueprint.

---

## Documents

- [Ecosystem Plan (Monorepo + Extensions)](00/01-ecosystem-plan.md): Monorepo layout, core boundary, extension panorama.
- [SSOT Alignment Checklist](00/02-ssot-alignment-checklist.md): SSOT baseline and code alignment checklist.
- [Closed-Loop Checklist (Ecosystem Completion)](00/03-closed-loop-checklist.md): Closed-loop completion checklist and boundaries.
- [Full Picture and Progress Control](00/04-full-picture-progress.md): Full-picture architecture map and progress ledger.
- [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](01/01-ir-execution-plan.md): IR foundation execution plan and migration stages.
- [Enterprise Agentic Platform Cutover Playbook](02/01-enterprise-agentic-platform-cutover-playbook.md): End-to-end Docker-first and GitLab-first cutover plan.
- [Cross-Dialog Continuity Protocol](02/02-cross-dialog-continuity-protocol.md): Session-boundary recovery contract for human plus multi-agent execution.
- [Execution Checkpoint Log Template](02/03-execution-checkpoint-log-template.md): Standardized checkpoint payload template for recoverable execution.
- [Archive: Enterprise Agentic Full Picture Blueprint](00/archive/04-enterprise-agentic-full-picture-blueprint.md): Historical full-picture blueprint retained only in archive.
- [Toolchain Integration and Replacement Matrix](02/05-toolchain-integration-and-replacement-matrix.md): Primary tool ownership and replacement triggers to avoid wheel reinvention.
- [Unattended Execution Full Roadmap](02/06-unattended-execution-full-roadmap.md): End-to-end stage ledger and command baseline for unattended full cutover.
- [Archive: Enterprise Agentic Master Execution Plan](00/archive/07-enterprise-agentic-master-execution-plan.md): Historical stream-level execution contract retained only in archive.
- [Agentic Toolchain Runtime Stack](02/08-agentic-toolchain-runtime-stack.md): Historical runtime substrate baseline that still includes legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter transitional components.
- [Provider Readiness Boundary Productionization Plan](02/09-provider-readiness-boundary-productionization-plan.md): Execution contract for the `provider_readiness` stage.
- [Archive: Authority Lock GitLab Single-Master Plan](00/archive/10-authority-lock-gitlab-single-master-plan.md): Historical `authority_lock` execution contract retained only in archive.
- [Provider-Authority Acceptance Gate Catalog](02/11-provider-authority-acceptance-gate-catalog.md): Unified gate catalog for provider and authority stages.
- [Cutover Stage Orchestration Protocol](02/12-cutover-stage-orchestration-protocol.md): Unattended semantic stage runner contract.
- [Archive: Information Architecture Canonicalization Plan](00/archive/13-information-architecture-canonicalization-plan.md): Historical topology and destructive cutover plan retained only in archive.
- [OpenSpec Inventory and Cutover Matrix](02/14-openspec-inventory-and-cutover-matrix.md): Historical inventory baseline; apply with `05_TOOL_CAPABILITY_CONTRACT...` for current tool-boundary interpretation.

---

## Related SSOT

- [Architecture Decision Records (ADR)](../adr/README.md)
- [Core Documents Index](../core/README.md)
- [Guides Index](../guides/README.md)
