# Local-First Decoupling Blueprint (Full Picture)

- **Status**: Active
- **Last Updated**: 2026-03-26

This directory provides three things:

1. Current state full picture (plain language, no concept detours)
1. Target end-state perfect design (local-first, pluggable, switchable master controller, no reinventing wheels)
1. Best landing path (including brief dual-track, deprecation marking window, and ultimate complete residual deletion)

## Current Authority Execution Chain (Only This Set Is Needed for Execution)

1. `bp-001-current-state-full-picture-plain-language.md`
1. `bp-002-target-end-state-perfect-design.md`
1. `bp-004-implementation-program-and-legacy-erasure.md`
1. `bp-005-ide-adapter-strategy-pycharm-vscode.md`
1. `bp-006-tool-capability-contract-openspec.md`
1. `bp-022-repo-ontology-and-repoos-control-plane.md`
1. `bp-008-execution-wave-status-and-next-batch.md`
1. `bp-016-p8-final-acceptance-and-baseline-freeze.md`
1. `bp-020-blueprint-authority-and-historical-entry-map.md`
1. `bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`

Default execution entry point:

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

---

## Historical Evidence Chain (Read-Only, Not Used as New Target Input)

1. `bp-007-w0-baseline-freeze-conflict-matrix.md`
1. `bp-009-stability-window-and-doc-governance-playbook.md`
1. `bp-010-p4-master-switch-live-verification.md`
1. `bp-011-p4-master-switch-snapshot-runbook.md`
1. `bp-012-p4-ops-cycle-live-verification.md`
1. `bp-013-active-scope-guard-and-provider-contract-decoupling.md`
1. `bp-014-p6-legacy-theme-pruning-roadmap.md`
1. `bp-015-p6-legacy-archive-candidate-queue.md`
1. `bp-017-run-mode-operations-and-slo.md`
1. `bp-019-monthly-full-chain-rehearsal-2026-03.md`

---

## Applicable Scope

- Work control plane (YouTrack / GitLab)
- Spec and decision plane (OpenSpec)
- Runtime governance (Docker-first)
- Document governance (DocOS)
- Repo ontology and RepoOS control plane
- Auto-evolution and opportunity discovery (opportunity/evolution)
- Multi-agent role coordination (10-seat constraint)

---

## Current Execution Principles

1. Stop adding new "weekly/monthly" cadence-based targets.
1. Retain only problem-triggered, risk-triggered, and change-triggered verification and fix actions.
1. Historical rehearsal documents are retained as evidence only; they are no longer used as new task sources.
