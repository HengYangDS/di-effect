# Blueprint Authority Chain and Historical Evidence Entry Map

- **Status**: Active
- **Last Updated**: 2026-03-27

## Purpose

Resolve the conflation problem in the blueprint directory of "which documents define current execution and which are merely historical evidence."

This file defines unified entry rules to prevent execution from being derailed by historical phase documents again.

______________________________________________________________________

## Current Authority Chain (Execution Basis)

The following documents belong to the current executable authority chain:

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
1. [`bp-008-execution-wave-status-and-next-batch.md`](bp-008-execution-wave-status-and-next-batch.md)
1. [`bp-016-acceptance-closeout-and-baseline-freeze.md`](bp-016-acceptance-closeout-and-baseline-freeze.md)
1. [`bp-020-blueprint-authority-and-historical-entry-map.md`](bp-020-blueprint-authority-and-historical-entry-map.md)
1. [`bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`](bp-021-problem-triggered-execution-and-handoff-hardening-plan.md)

Current execution default entry point:

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

______________________________________________________________________

## Historical Evidence Chain (Read-Only Reference)

The following documents are retained as historical evidence and are not used as new task inputs:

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

## Conflict Resolution Rules

When conflicts arise between documents, resolve by the following priority:

1. `16` (acceptance closeout and baseline freeze) takes precedence over historical phase documents.
1. `24` (kernel coverage and convergence map) takes precedence over ad hoc subsystem-only end-state models and unclassified mechanism coverage claims.
1. `23` (subject-transition kernel blueprint) takes precedence over ad hoc session-local target designs, token-flow guesses, and informal agent workflow notes.
1. `08` (current execution wave status) takes precedence over stale wave checklists and historical status snapshots.
1. `21` (trigger entry and handoff contract) takes precedence over old phase command examples.
1. The historical evidence chain only provides "what was done at the time"; it does not define "what should be done now."

______________________________________________________________________

## Maintenance Constraints

1. New blueprint documents must be explicitly classified as "authority chain" or "historical evidence chain."
1. Adding "unclassified" documents to the blueprint index is not allowed.
1. If historical evidence conflicts with current authority, only update the authoritative document; do not reverse-modify historical fact records.
1. Reintroducing weekly/monthly cadence targets into the authority chain is forbidden.
