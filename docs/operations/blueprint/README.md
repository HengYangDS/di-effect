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

1. [`bp-001-repository-mechanism-landscape.md`][planning-bp-001]
1. [`bp-002-local-first-pluggable-architecture.md`][planning-bp-002]
1. [`bp-004-implementation-program-and-residue-erasure.md`][planning-bp-004]
1. [`bp-005-ide-adapter-strategy-pycharm-vscode.md`][planning-bp-005]
1. [`bp-006-tool-capability-contract-openspec.md`][planning-bp-006]
1. [`bp-022-repo-ontology-and-repoos-control-plane.md`][planning-bp-022]
1. [`bp-023-subject-transition-kernel-blueprint.md`][planning-bp-023] Subject-Transition Kernel
   Blueprint
1. [`bp-024-full-mechanism-coverage-and-convergence-map.md`][planning-bp-024] Kernel Coverage And
   Convergence Map
1. [`bp-025-kernel-convergence-and-residue-erasure.md`][planning-bp-025]
1. [`bp-026-tao-system-full-landing-plan.md`](bp-026-tao-system-full-landing-plan.md)
1. [`bp-027-dual-rail-transition-runtime-closure.md`][planning-bp-027]
1. [`bp-033-dual-rail-architecture-and-roadmap.md`][planning-bp-033]
1. [`bp-034-dual-rail-perfect-terminal-architecture.md`][planning-bp-034]
1. [`bp-035-terminal-architecture-canonical-blueprint.md`][planning-bp-035]
1. [`bp-036-event-bus-runtime-substrate-adoption.md`][planning-bp-036]
1. [`bp-037-framework-dependency-retirement-selection.md`][planning-bp-037]
1. [`bp-038-data-quant-hotpath-architecture.md`][planning-bp-038]
1. [`bp-039-package-topology-core-convergence.md`][planning-bp-039]
1. [`bp-040-closure-validation-worktree-closeout.md`][planning-bp-040]
1. [`bp-032-convergence-velocity-and-close-first-execution-protocol.md`][planning-bp-032]
1. [`bp-008-execution-wave-status-and-next-batch.md`][planning-bp-008]
1. [`bp-016-acceptance-closeout-and-baseline-freeze.md`][planning-bp-016]
1. [`bp-020-blueprint-authority-and-historical-entry-map.md`][planning-bp-020]
1. [`bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`][planning-bp-021]

Default execution entry point:

1. `di-effect repo autonomy acceptance problem-triggered --trigger <type>`

---

## Historical Evidence Chain (Read-Only, Not Used as New Target Input)

These documents remain on disk for traceability, but the DocOS registry marks them as `archived` so
they do not present themselves as active authority.

1. [`bp-007-w0-baseline-freeze-conflict-matrix.md`][planning-bp-007]
1. [`bp-009-stability-window-and-doc-governance-playbook.md`][planning-bp-009]
1. [`bp-010-p4-master-switch-live-verification.md`][planning-bp-010]
1. [`bp-011-p4-master-switch-snapshot-runbook.md`][planning-bp-011]
1. [`bp-012-p4-ops-cycle-live-verification.md`][planning-bp-012]
1. [`bp-013-active-scope-guard-and-provider-contract-decoupling.md`][planning-bp-013]
1. [`bp-014-p6-residue-theme-pruning-roadmap.md`][planning-bp-014]
1. [`bp-015-p6-residue-archive-candidate-queue.md`][planning-bp-015]
1. [`bp-017-run-mode-operations-and-slo.md`](bp-017-run-mode-operations-and-slo.md)
1. [`bp-019-monthly-full-chain-rehearsal-2026-03.md`][planning-bp-019]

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

Low-value sealed templates are not retained just because they are historical. The former weekly
run-mode report template was deleted after the problem-triggered operations model made fixed cadence
reporting obsolete; recover that template from git history only if audit evidence specifically
requires it.

[planning-bp-001]: bp-001-repository-mechanism-landscape.md
[planning-bp-002]: bp-002-local-first-pluggable-architecture.md
[planning-bp-004]: bp-004-implementation-program-and-residue-erasure.md
[planning-bp-005]: bp-005-ide-adapter-strategy-pycharm-vscode.md
[planning-bp-006]: bp-006-tool-capability-contract-openspec.md
[planning-bp-007]: bp-007-w0-baseline-freeze-conflict-matrix.md
[planning-bp-008]: bp-008-execution-wave-status-and-next-batch.md
[planning-bp-009]: bp-009-stability-window-and-doc-governance-playbook.md
[planning-bp-010]: bp-010-p4-master-switch-live-verification.md
[planning-bp-011]: bp-011-p4-master-switch-snapshot-runbook.md
[planning-bp-012]: bp-012-p4-ops-cycle-live-verification.md
[planning-bp-013]: bp-013-active-scope-guard-and-provider-contract-decoupling.md
[planning-bp-014]: bp-014-p6-residue-theme-pruning-roadmap.md
[planning-bp-015]: bp-015-p6-residue-archive-candidate-queue.md
[planning-bp-016]: bp-016-acceptance-closeout-and-baseline-freeze.md
[planning-bp-019]: bp-019-monthly-full-chain-rehearsal-2026-03.md
[planning-bp-020]: bp-020-blueprint-authority-and-historical-entry-map.md
[planning-bp-021]: bp-021-problem-triggered-execution-and-handoff-hardening-plan.md
[planning-bp-022]: bp-022-repo-ontology-and-repoos-control-plane.md
[planning-bp-023]: bp-023-subject-transition-kernel-blueprint.md
[planning-bp-024]: bp-024-full-mechanism-coverage-and-convergence-map.md
[planning-bp-025]: bp-025-kernel-convergence-and-residue-erasure.md
[planning-bp-027]: bp-027-dual-rail-transition-runtime-closure.md
[planning-bp-032]: bp-032-convergence-velocity-and-close-first-execution-protocol.md
[planning-bp-033]: bp-033-dual-rail-architecture-and-roadmap.md
[planning-bp-034]: bp-034-dual-rail-perfect-terminal-architecture.md
[planning-bp-035]: bp-035-terminal-architecture-canonical-blueprint.md
[planning-bp-036]: bp-036-event-bus-runtime-substrate-adoption.md
[planning-bp-037]: bp-037-framework-dependency-retirement-selection.md
[planning-bp-038]: bp-038-data-quant-hotpath-architecture.md
[planning-bp-039]: bp-039-package-topology-core-convergence.md
[planning-bp-040]: bp-040-closure-validation-worktree-closeout.md
