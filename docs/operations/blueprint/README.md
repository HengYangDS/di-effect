---
Status: stable
Date: 2026-04-14
---

# Local-First Decoupling Blueprint

- **Status**: Active
- **Last Updated**: 2026-04-23

This directory provides four things:

1. Repository mechanism landscape (as-is mechanism map without concept detours)
1. Local-first pluggable architecture (repo-local `control_plane` authority, GitLab projection,
   capability reuse first)
1. Implementation program and residue erasure (landing path, deprecation window, and residual
   deletion order)
1. Full mechanism coverage and convergence map (proof that current mechanisms collapse into one
   kernel without islands)

## Current Authority Execution Chain (Only This Set Is Needed for Execution)

1. [`bp-001-repository-mechanism-landscape.md`][runbook-bp-001-repository-mechanism-landscape]
1. [`bp-002-local-first-pluggable-architecture.md`][runbook-bp-002-local-first-pluggable-architecture]
1. [`bp-004-implementation-program-and-residue-erasure.md`][runbook-bp-004-implementation-program-and-residue-erasure]
1. [`bp-005-ide-adapter-strategy-pycharm-vscode.md`][runbook-bp-005-ide-adapter-strategy-pycharm-vscode]
1. [`bp-006-tool-capability-contract-openspec.md`][runbook-bp-006-tool-capability-contract-openspec]
1. [`bp-022-repo-ontology-and-repoos-control-plane.md`][runbook-bp-022-repo-ontology-and-repoos-control-plane]
1. [`bp-023-subject-transition-kernel-blueprint.md`][runbook-bp-023-subject-transition-kernel-blueprint]
   Subject-Transition Kernel Blueprint
1. [`bp-024-full-mechanism-coverage-and-convergence-map.md`][runbook-bp-024-full-mechanism-coverage-and-convergence-map]
   Kernel Coverage And Convergence Map
1. [`bp-025-kernel-convergence-and-residue-erasure.md`][runbook-bp-025-kernel-convergence-and-residue-erasure]
1. [`bp-026-tao-system-full-landing-plan.md`](bp-026-tao-system-full-landing-plan.md)
1. [`bp-027-dual-rail-transition-runtime-closure.md`][runbook-bp-027-dual-rail-transition-runtime-closure]
1. [`bp-033-dual-rail-architecture-and-roadmap.md`][runbook-bp-033-dual-rail-architecture-and-roadmap]
1. [`bp-034-dual-rail-perfect-terminal-architecture.md`][runbook-bp-034-dual-rail-perfect-terminal-architecture]
1. [`bp-035-terminal-architecture-canonical-blueprint.md`][runbook-bp-035-terminal-architecture-canonical-blueprint]
1. [`bp-036-event-bus-runtime-substrate-adoption.md`][runbook-bp-036-event-bus-runtime-substrate-adoption]
1. [`bp-037-framework-dependency-retirement-selection.md`][runbook-bp-037-framework-dependency-retirement-selection]
1. [`bp-038-data-quant-hotpath-architecture.md`][runbook-bp-038-data-quant-hotpath-architecture]
1. [`bp-039-package-topology-core-convergence.md`][runbook-bp-039-package-topology-core-convergence]
1. [`bp-040-closure-validation-worktree-closeout.md`][runbook-bp-040-closure-validation-worktree-closeout]
1. [`bp-032-convergence-velocity-and-close-first-execution-protocol.md`][runbook-bp-032-convergence-velocity-and-close-first-execution-protocol]
1. [`bp-008-execution-wave-status-and-next-batch.md`][runbook-bp-008-execution-wave-status-and-next-batch]
1. [`bp-016-acceptance-closeout-and-baseline-freeze.md`][runbook-bp-016-acceptance-closeout-and-baseline-freeze]
1. [`bp-020-blueprint-authority-and-historical-entry-map.md`][runbook-bp-020-blueprint-authority-and-historical-entry-map]
1. [`bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`][runbook-bp-021-problem-triggered-execution-and-handoff-hardening-plan]

Default execution entry point:

1. `di-effect repo autonomy acceptance problem-triggered --trigger <type>`

---

## Historical Evidence Chain (Read-Only, Not Used as New Target Input)

These documents remain on disk for traceability, but the DocOS registry marks them as `archived` so
they do not present themselves as active authority.

1. [`bp-007-w0-baseline-freeze-conflict-matrix.md`][runbook-bp-007-w0-baseline-freeze-conflict-matrix]
1. [`bp-009-stability-window-and-doc-governance-playbook.md`][runbook-bp-009-stability-window-and-doc-governance-playbook]
1. [`bp-010-p4-master-switch-live-verification.md`][runbook-bp-010-p4-master-switch-live-verification]
1. [`bp-011-p4-master-switch-snapshot-runbook.md`][runbook-bp-011-p4-master-switch-snapshot-runbook]
1. [`bp-012-p4-ops-cycle-live-verification.md`][runbook-bp-012-p4-ops-cycle-live-verification]
1. [`bp-013-active-scope-guard-and-provider-contract-decoupling.md`][runbook-bp-013-active-scope-guard-and-provider-contract-decoupling]
1. [`bp-014-p6-residue-theme-pruning-roadmap.md`][runbook-bp-014-p6-residue-theme-pruning-roadmap]
1. [`bp-015-p6-residue-archive-candidate-queue.md`][runbook-bp-015-p6-residue-archive-candidate-queue]
1. [`bp-017-run-mode-operations-and-slo.md`](bp-017-run-mode-operations-and-slo.md)
1. [`bp-019-monthly-full-chain-rehearsal-2026-03.md`][runbook-bp-019-monthly-full-chain-rehearsal-2026-03]

---

## Applicable Scope

- Worktree-first local collaboration and GitLab remote projection
- Spec and decision plane (OpenSpec)
- Runtime governance (Docker-first)
- Document governance (DocOS)
- Repo ontology and RepoOS control plane
- Auto-evolution and opportunity discovery (opportunity/evolution)
- Dynamic human + coordinator + worker collaboration

---

## Current Execution Principles

1. Stop adding new "weekly/monthly" cadence-based targets.
1. Retain only problem-triggered, risk-triggered, and change-triggered verification and fix actions.
1. Historical rehearsal documents are retained as evidence only; they are no longer used as new task
   sources.

[runbook-bp-001-repository-mechanism-landscape]: bp-001-repository-mechanism-landscape.md
[runbook-bp-002-local-first-pluggable-architecture]: bp-002-local-first-pluggable-architecture.md
[runbook-bp-004-implementation-program-and-residue-erasure]: bp-004-implementation-program-and-residue-erasure.md
[runbook-bp-005-ide-adapter-strategy-pycharm-vscode]: bp-005-ide-adapter-strategy-pycharm-vscode.md
[runbook-bp-006-tool-capability-contract-openspec]: bp-006-tool-capability-contract-openspec.md
[runbook-bp-007-w0-baseline-freeze-conflict-matrix]: bp-007-w0-baseline-freeze-conflict-matrix.md
[runbook-bp-008-execution-wave-status-and-next-batch]: bp-008-execution-wave-status-and-next-batch.md
[runbook-bp-009-stability-window-and-doc-governance-playbook]: bp-009-stability-window-and-doc-governance-playbook.md
[runbook-bp-010-p4-master-switch-live-verification]: bp-010-p4-master-switch-live-verification.md
[runbook-bp-011-p4-master-switch-snapshot-runbook]: bp-011-p4-master-switch-snapshot-runbook.md
[runbook-bp-012-p4-ops-cycle-live-verification]: bp-012-p4-ops-cycle-live-verification.md
[runbook-bp-013-active-scope-guard-and-provider-contract-decoupling]: bp-013-active-scope-guard-and-provider-contract-decoupling.md
[runbook-bp-014-p6-residue-theme-pruning-roadmap]: bp-014-p6-residue-theme-pruning-roadmap.md
[runbook-bp-015-p6-residue-archive-candidate-queue]: bp-015-p6-residue-archive-candidate-queue.md
[runbook-bp-016-acceptance-closeout-and-baseline-freeze]: bp-016-acceptance-closeout-and-baseline-freeze.md
[runbook-bp-019-monthly-full-chain-rehearsal-2026-03]: bp-019-monthly-full-chain-rehearsal-2026-03.md
[runbook-bp-020-blueprint-authority-and-historical-entry-map]: bp-020-blueprint-authority-and-historical-entry-map.md
[runbook-bp-021-problem-triggered-execution-and-handoff-hardening-plan]: bp-021-problem-triggered-execution-and-handoff-hardening-plan.md
[runbook-bp-022-repo-ontology-and-repoos-control-plane]: bp-022-repo-ontology-and-repoos-control-plane.md
[runbook-bp-023-subject-transition-kernel-blueprint]: bp-023-subject-transition-kernel-blueprint.md
[runbook-bp-024-full-mechanism-coverage-and-convergence-map]: bp-024-full-mechanism-coverage-and-convergence-map.md
[runbook-bp-025-kernel-convergence-and-residue-erasure]: bp-025-kernel-convergence-and-residue-erasure.md
[runbook-bp-027-dual-rail-transition-runtime-closure]: bp-027-dual-rail-transition-runtime-closure.md
[runbook-bp-032-convergence-velocity-and-close-first-execution-protocol]: bp-032-convergence-velocity-and-close-first-execution-protocol.md
[runbook-bp-033-dual-rail-architecture-and-roadmap]: bp-033-dual-rail-architecture-and-roadmap.md
[runbook-bp-034-dual-rail-perfect-terminal-architecture]: bp-034-dual-rail-perfect-terminal-architecture.md
[runbook-bp-035-terminal-architecture-canonical-blueprint]: bp-035-terminal-architecture-canonical-blueprint.md
[runbook-bp-036-event-bus-runtime-substrate-adoption]: bp-036-event-bus-runtime-substrate-adoption.md
[runbook-bp-037-framework-dependency-retirement-selection]: bp-037-framework-dependency-retirement-selection.md
[runbook-bp-038-data-quant-hotpath-architecture]: bp-038-data-quant-hotpath-architecture.md
[runbook-bp-039-package-topology-core-convergence]: bp-039-package-topology-core-convergence.md
[runbook-bp-040-closure-validation-worktree-closeout]: bp-040-closure-validation-worktree-closeout.md
