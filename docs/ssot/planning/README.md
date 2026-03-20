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

1. [Local-First Decoupling Blueprint README](../../local-first-decoupling-blueprint/README.md)
1. [Current State Full Picture](../../local-first-decoupling-blueprint/01_CURRENT_STATE_FULL_PICTURE_PLAIN_LANGUAGE.md)
1. [Target End State Perfect Design](../../local-first-decoupling-blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md)
1. [Implementation Program And Legacy Erasure](../../local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md)
1. [Tool Capability Contract](../../local-first-decoupling-blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC_SPECKIT_SPECFACT.md)

When a statement in this planning directory conflicts with the blueprint set above, treat this
planning entry as historical and resolve in favor of the blueprint.

---

## Documents

- [Ecosystem Plan (Monorepo + Extensions)](00/01_ECOSYSTEM_PLAN.md): Monorepo layout, core boundary, extension panorama.
- [SSOT Alignment Checklist](00/02_SSOT_ALIGNMENT_CHECKLIST.md): SSOT baseline and code alignment checklist.
- [Closed-Loop Checklist (Ecosystem Completion)](00/03_CLOSED_LOOP_CHECKLIST.md): Closed-loop completion checklist and boundaries.
- [Full Picture and Progress Control](00/04_FULL_PICTURE_PROGRESS.md): Full-picture architecture map and progress ledger.
- [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](01/01_IR_EXECUTION_PLAN.md): IR foundation execution plan and migration stages.
- [Enterprise Agentic Platform Cutover Playbook](02/01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md): End-to-end Docker-first and GitLab-first cutover plan.
- [Cross-Dialog Continuity Protocol](02/02_CROSS_DIALOG_CONTINUITY_PROTOCOL.md): Session-boundary recovery contract for human plus multi-agent execution.
- [Execution Checkpoint Log Template](02/03_EXECUTION_CHECKPOINT_LOG_TEMPLATE.md): Standardized checkpoint payload template for recoverable execution.
- [Archive: Enterprise Agentic Full Picture Blueprint](00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md): Historical full-picture blueprint retained only in archive.
- [Toolchain Integration and Replacement Matrix](02/05_TOOLCHAIN_INTEGRATION_AND_REPLACEMENT_MATRIX.md): Primary tool ownership and replacement triggers to avoid wheel reinvention.
- [Unattended Execution Full Roadmap](02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md): End-to-end stage ledger and command baseline for unattended full cutover.
- [Archive: Enterprise Agentic Master Execution Plan](00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md): Historical stream-level execution contract retained only in archive.
- [Agentic Toolchain Runtime Stack](02/08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md): Historical runtime substrate baseline that still includes legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter transitional components.
- [Provider Readiness Boundary Productionization Plan](02/09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md): Execution contract for the `provider_readiness` stage.
- [Archive: Authority Lock GitLab Single-Master Plan](00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md): Historical `authority_lock` execution contract retained only in archive.
- [Provider-Authority Acceptance Gate Catalog](02/11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md): Unified gate catalog for provider and authority stages.
- [Cutover Stage Orchestration Protocol](02/12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md): Unattended semantic stage runner contract.
- [Archive: Information Architecture Canonicalization Plan](00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md): Historical topology and destructive cutover plan retained only in archive.
- [OpenSpec Inventory and Cutover Matrix](02/14_OPENSPEC_INVENTORY_AND_CUTOVER_MATRIX.md): Historical inventory baseline; apply with `05_TOOL_CAPABILITY_CONTRACT...` for current tool-boundary interpretation.

---

## Related SSOT

- [Architecture Decision Records (ADR)](../adr/README.md)
- [Core Documents Index](../core/README.md)
- [Guides Index](../guides/README.md)
