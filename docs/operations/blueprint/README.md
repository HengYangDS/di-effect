# Local-First Decoupling Blueprint

- **Status**: Active
- **Last Updated**: 2026-03-27

This directory provides four things:

1. Repository mechanism landscape (as-is mechanism map without concept detours)
1. Local-first pluggable architecture (target architecture, switchable master controller, capability reuse first)
1. Implementation program and legacy erasure (landing path, deprecation window, and residual deletion order)
1. Full mechanism coverage and convergence map (proof that current mechanisms collapse into one kernel without islands)

## Current Authority Execution Chain (Only This Set Is Needed for Execution)

1. [`bp-001-repository-mechanism-landscape.md`](bp-001-repository-mechanism-landscape.md)
1. [`bp-002-local-first-pluggable-architecture.md`](bp-002-local-first-pluggable-architecture.md)
1. [`bp-004-implementation-program-and-legacy-erasure.md`](bp-004-implementation-program-and-legacy-erasure.md)
1. [`bp-005-ide-adapter-strategy-pycharm-vscode.md`](bp-005-ide-adapter-strategy-pycharm-vscode.md)
1. [`bp-006-tool-capability-contract-openspec.md`](bp-006-tool-capability-contract-openspec.md)
1. [`bp-022-repo-ontology-and-repoos-control-plane.md`](bp-022-repo-ontology-and-repoos-control-plane.md)
1. [`bp-023-claim-centric-living-system-blueprint.md`](bp-023-claim-centric-living-system-blueprint.md)
   Subject-Transition Kernel Blueprint
1. [`bp-024-full-mechanism-coverage-and-convergence-map.md`](bp-024-full-mechanism-coverage-and-convergence-map.md)
   Kernel Coverage And Convergence Map
1. [`bp-025-kernel-convergence-and-residue-erasure.md`](bp-025-kernel-convergence-and-residue-erasure.md)
1. [`bp-008-execution-wave-status-and-next-batch.md`](bp-008-execution-wave-status-and-next-batch.md)
1. [`bp-016-acceptance-closeout-and-baseline-freeze.md`](bp-016-acceptance-closeout-and-baseline-freeze.md)
1. [`bp-020-blueprint-authority-and-historical-entry-map.md`](bp-020-blueprint-authority-and-historical-entry-map.md)
1. [`bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`](bp-021-problem-triggered-execution-and-handoff-hardening-plan.md)

Default execution entry point:

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

______________________________________________________________________

## Historical Evidence Chain (Read-Only, Not Used as New Target Input)

1. [`bp-007-w0-baseline-freeze-conflict-matrix.md`](bp-007-w0-baseline-freeze-conflict-matrix.md)
1. [`bp-009-stability-window-and-doc-governance-playbook.md`](bp-009-stability-window-and-doc-governance-playbook.md)
1. [`bp-010-p4-master-switch-live-verification.md`](bp-010-p4-master-switch-live-verification.md)
1. [`bp-011-p4-master-switch-snapshot-runbook.md`](bp-011-p4-master-switch-snapshot-runbook.md)
1. [`bp-012-p4-ops-cycle-live-verification.md`](bp-012-p4-ops-cycle-live-verification.md)
1. [`bp-013-active-scope-guard-and-provider-contract-decoupling.md`](bp-013-active-scope-guard-and-provider-contract-decoupling.md)
1. [`bp-014-p6-legacy-theme-pruning-roadmap.md`](bp-014-p6-legacy-theme-pruning-roadmap.md)
1. [`bp-015-p6-legacy-archive-candidate-queue.md`](bp-015-p6-legacy-archive-candidate-queue.md)
1. [`bp-017-run-mode-operations-and-slo.md`](bp-017-run-mode-operations-and-slo.md)
1. [`bp-019-monthly-full-chain-rehearsal-2026-03.md`](bp-019-monthly-full-chain-rehearsal-2026-03.md)

______________________________________________________________________

## Applicable Scope

- Worktree-first local collaboration and GitLab remote projection
- Spec and decision plane (OpenSpec)
- Runtime governance (Docker-first)
- Document governance (DocOS)
- Repo ontology and RepoOS control plane
- Auto-evolution and opportunity discovery (opportunity/evolution)
- Dynamic human + coordinator + worker collaboration

______________________________________________________________________

## Current Execution Principles

1. Stop adding new "weekly/monthly" cadence-based targets.
1. Retain only problem-triggered, risk-triggered, and change-triggered verification and fix actions.
1. Historical rehearsal documents are retained as evidence only; they are no longer used as new task sources.
