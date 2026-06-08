---
Status: stable
Date: 2026-04-14
---

# Blueprint Authority Chain and Historical Evidence Entry Map

- **Status**: Active
- **Last Updated**: 2026-04-23

## Purpose

Resolve the conflation problem in the blueprint directory of "which documents define current
execution and which are merely historical evidence."

This file defines unified entry rules to prevent execution from being derailed by historical phase
documents again.

---

## Current Authority Chain (Execution Basis)

The following documents belong to the current executable authority chain:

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
1. [`bp-032-convergence-velocity-and-close-first-execution-protocol.md`][runbook-bp-032-convergence-velocity-and-close-first-execution-protocol]
1. [`bp-008-execution-wave-status-and-next-batch.md`][runbook-bp-008-execution-wave-status-and-next-batch]
1. [`bp-016-acceptance-closeout-and-baseline-freeze.md`][runbook-bp-016-acceptance-closeout-and-baseline-freeze]
1. [`bp-020-blueprint-authority-and-historical-entry-map.md`][runbook-bp-020-blueprint-authority-and-historical-entry-map]
1. [`bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`][runbook-bp-021-problem-triggered-execution-and-handoff-hardening-plan]

Current execution default entry point:

1. `di-effect repo autonomy acceptance problem-triggered --trigger <type>`

---

## Historical Evidence Chain (Read-Only Reference)

The following documents are retained as historical evidence and are not used as new task inputs:

DocOS registry status for these documents is `archived`, even when the physical path is temporarily
retained for traceability.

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

## Conflict Resolution Rules

When conflicts arise between documents, resolve by the following priority:

1. `16` (acceptance closeout and baseline freeze) takes precedence over historical phase documents.
1. `24` (kernel coverage and convergence map) takes precedence over ad hoc subsystem-only end-state
   models and unclassified mechanism coverage claims.
1. `23` (subject-transition kernel blueprint) takes precedence over ad hoc session-local target
   designs, token-flow guesses, and informal agent workflow notes.
1. `32` (convergence velocity and close-first protocol) takes precedence over giant-batch
   continuation habits, end-of-session closeout habits, and ad hoc "finish subsequent" task slicing.
1. `08` (current execution wave status) takes precedence over stale wave checklists and historical
   status snapshots.
1. `21` (trigger entry and handoff contract) takes precedence over old phase command examples.
1. The historical evidence chain only provides "what was done at the time"; it does not define "what
   should be done now."

---

## Maintenance Constraints

1. New blueprint documents must be explicitly classified as "authority chain" or "historical
   evidence chain."
1. Adding "unclassified" documents to the blueprint index is not allowed.
1. If historical evidence conflicts with current authority, only update the authoritative document;
   do not reverse-modify historical fact records.
1. Reintroducing weekly/monthly cadence targets into the authority chain is forbidden.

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
