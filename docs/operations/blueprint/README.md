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

1. [`bp-001-repository-mechanism-landscape.md`][ref-1]
1. [`bp-002-local-first-pluggable-architecture.md`][ref-2]
1. [`bp-004-implementation-program-and-residue-erasure.md`][ref-3]
1. [`bp-005-ide-adapter-strategy-pycharm-vscode.md`][ref-4]
1. [`bp-006-tool-capability-contract-openspec.md`][ref-5]
1. [`bp-022-repo-ontology-and-repoos-control-plane.md`][ref-6]
1. [`bp-023-subject-transition-kernel-blueprint.md`][ref-7] Subject-Transition Kernel Blueprint
1. [`bp-024-full-mechanism-coverage-and-convergence-map.md`][ref-8] Kernel Coverage And Convergence
   Map
1. [`bp-025-kernel-convergence-and-residue-erasure.md`][ref-9]
1. [`bp-026-tao-system-full-landing-plan.md`](bp-026-tao-system-full-landing-plan.md)
1. [`bp-027-dual-rail-transition-runtime-closure.md`][ref-24]
1. [`bp-033-dual-rail-architecture-and-roadmap.md`][ref-25]
1. [`bp-034-dual-rail-perfect-terminal-architecture.md`][ref-26]
1. [`bp-035-terminal-architecture-canonical-blueprint.md`][ref-27]
1. [`bp-036-event-bus-runtime-substrate-adoption.md`][ref-28]
1. [`bp-037-framework-dependency-retirement-selection.md`][ref-29]
1. [`bp-038-data-quant-hotpath-architecture.md`][ref-30]
1. [`bp-039-package-topology-core-convergence.md`][ref-31]
1. [`bp-040-final-validation-worktree-closeout.md`][ref-32]
1. [`bp-032-convergence-velocity-and-close-first-execution-protocol.md`][ref-10]
1. [`bp-008-execution-wave-status-and-next-batch.md`][ref-11]
1. [`bp-016-acceptance-closeout-and-baseline-freeze.md`][ref-12]
1. [`bp-020-blueprint-authority-and-historical-entry-map.md`][ref-13]
1. [`bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`][ref-14]

Default execution entry point:

1. `di-effect repo autonomy acceptance problem-triggered --trigger <type>`

---

## Historical Evidence Chain (Read-Only, Not Used as New Target Input)

These documents remain on disk for traceability, but the DocOS registry marks them as `archived` so
they do not present themselves as active authority.

1. [`bp-007-w0-baseline-freeze-conflict-matrix.md`][ref-15]
1. [`bp-009-stability-window-and-doc-governance-playbook.md`][ref-16]
1. [`bp-010-p4-master-switch-live-verification.md`][ref-17]
1. [`bp-011-p4-master-switch-snapshot-runbook.md`][ref-18]
1. [`bp-012-p4-ops-cycle-live-verification.md`][ref-19]
1. [`bp-013-active-scope-guard-and-provider-contract-decoupling.md`][ref-20]
1. [`bp-014-p6-residue-theme-pruning-roadmap.md`][ref-21]
1. [`bp-015-p6-residue-archive-candidate-queue.md`][ref-22]
1. [`bp-017-run-mode-operations-and-slo.md`](bp-017-run-mode-operations-and-slo.md)
1. [`bp-019-monthly-full-chain-rehearsal-2026-03.md`][ref-23]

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

[ref-1]: bp-001-repository-mechanism-landscape.md
[ref-10]: bp-032-convergence-velocity-and-close-first-execution-protocol.md
[ref-11]: bp-008-execution-wave-status-and-next-batch.md
[ref-12]: bp-016-acceptance-closeout-and-baseline-freeze.md
[ref-13]: bp-020-blueprint-authority-and-historical-entry-map.md
[ref-14]: bp-021-problem-triggered-execution-and-handoff-hardening-plan.md
[ref-15]: bp-007-w0-baseline-freeze-conflict-matrix.md
[ref-16]: bp-009-stability-window-and-doc-governance-playbook.md
[ref-17]: bp-010-p4-master-switch-live-verification.md
[ref-18]: bp-011-p4-master-switch-snapshot-runbook.md
[ref-19]: bp-012-p4-ops-cycle-live-verification.md
[ref-2]: bp-002-local-first-pluggable-architecture.md
[ref-20]: bp-013-active-scope-guard-and-provider-contract-decoupling.md
[ref-21]: bp-014-p6-residue-theme-pruning-roadmap.md
[ref-22]: bp-015-p6-residue-archive-candidate-queue.md
[ref-23]: bp-019-monthly-full-chain-rehearsal-2026-03.md
[ref-24]: bp-027-dual-rail-transition-runtime-closure.md
[ref-25]: bp-033-dual-rail-architecture-and-roadmap.md
[ref-26]: bp-034-dual-rail-perfect-terminal-architecture.md
[ref-27]: bp-035-terminal-architecture-canonical-blueprint.md
[ref-28]: bp-036-event-bus-runtime-substrate-adoption.md
[ref-29]: bp-037-framework-dependency-retirement-selection.md
[ref-3]: bp-004-implementation-program-and-residue-erasure.md
[ref-30]: bp-038-data-quant-hotpath-architecture.md
[ref-31]: bp-039-package-topology-core-convergence.md
[ref-32]: bp-040-final-validation-worktree-closeout.md
[ref-4]: bp-005-ide-adapter-strategy-pycharm-vscode.md
[ref-5]: bp-006-tool-capability-contract-openspec.md
[ref-6]: bp-022-repo-ontology-and-repoos-control-plane.md
[ref-7]: bp-023-subject-transition-kernel-blueprint.md
[ref-8]: bp-024-full-mechanism-coverage-and-convergence-map.md
[ref-9]: bp-025-kernel-convergence-and-residue-erasure.md
