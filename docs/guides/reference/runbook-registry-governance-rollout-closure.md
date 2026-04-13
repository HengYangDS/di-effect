# Runbook Governance Rollout Closure

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](runbook-registry.md#runbook-index)

Governance rollout stages, evidence gates, and zero-residual closure rules extracted from the
[runbook registry](runbook-registry.md) entrypoint.

## Contents

- [Purpose](#purpose)
- [Runtime Prerequisites](#runtime-prerequisites)
- [Zero-Residual Contract](#zero-residual-contract)
- [Program Timeline](#program-timeline)
- [Accelerated Closure Program (Current Execution Authority)](#accelerated-closure-program-current-execution-authority)
- [Global Preflight](#global-preflight)
- [Stage `baseline_integrity` (Weeks 1-2)](#stage-baseline_integrity-weeks-1-2)
- [Stage `boundary_hardening` (Weeks 3-5)](#stage-boundary_hardening-weeks-3-5)
- [Stage `drift_automation` (Weeks 6-8)](#stage-drift_automation-weeks-6-8)
- [Stage `release_governance` (Weeks 9-12)](#stage-release_governance-weeks-9-12)
- [Hard Closure Gate (No Residuals)](#hard-closure-gate-no-residuals)
- [Required Handoff Package](#required-handoff-package)
- [Escalation and Re-open Rules](#escalation-and-re-open-rules)

______________________________________________________________________

## Purpose

Execute the repository governance program as an operational system with explicit stage gates, evidence outputs, and hard closure rules.

This runbook is the implementation surface for the 12-week governance plan and defines how to finish with zero unresolved governance residuals.

______________________________________________________________________

## Runtime Prerequisites

1. Docker engine is running for Docker-first gate steps (`just ci-fast`, `just ci-strict`).
1. `just` and Python tooling are available in the active environment.
1. Break-glass host execution requires explicit approval and recorded evidence.

______________________________________________________________________

## Zero-Residual Contract

1. A stage is open until every listed command succeeds and every exit criterion is satisfied.
1. Any failed gate reopens the active stage.
1. Break-glass host execution is emergency-only and must be recorded in evidence.
1. Release readiness is blocked when unresolved governance findings exist.

______________________________________________________________________

## Program Timeline

| Stage                | Window     | Objective                                 | Hard Exit Gate                                             |
| -------------------- | ---------- | ----------------------------------------- | ---------------------------------------------------------- |
| `baseline_integrity` | Weeks 1-2  | baseline integrity and reproducibility    | policy, registry, and compliance checks pass without drift |
| `boundary_hardening` | Weeks 3-5  | boundary hardening and parity enforcement | Docker-first boundary checks and strict CI lane pass       |
| `drift_automation`   | Weeks 6-8  | drift automation and trend visibility     | governance scorecard and weekly trend reports are stable   |
| `release_governance` | Weeks 9-12 | release governance contract               | release checklist passes with auditable evidence package   |

______________________________________________________________________

## Accelerated Closure Program (Current Execution Authority)

Use this section when rapid convergence is required. It supersedes passive timeline pacing and defines an execution-first closure path with no open technical residuals.

### A. Control lane (must stay green every day)

| Step | Command                                                                          | Target                                            |
| ---- | -------------------------------------------------------------------------------- | ------------------------------------------------- |
| A1   | `just ci-strict-fastlocal`                                                       | deterministic fast convergence gate remains green |
| A2   | `python -m scripts.sync.sync_ci_templates --check --require-present`             | hosted CI template parity is preserved            |
| A3   | `python -m scripts.docs.generate_ssot_views --source filesystem --prune --check` | SSOT control-plane registry remains synchronized  |
| A4   | `python -m scripts.run.run_ty`                                                   | type-system debt cannot silently regress          |

Rules:

1. If A1 fails, pause feature work and remediate before adding new governance scope.
1. If A2 fails, fix template source (`.config/ci/*.template`; see [`.config/ci/README.md`](../../../.config/ci/README.md)) before hosted outputs.
1. If A3 fails, regenerate and re-check in the same change set.

### B. Parallel remediation streams (run concurrently)

| Stream | Scope                              | Primary Command Surface                                            | Exit Gate                                                 |
| ------ | ---------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------- |
| S1     | type-system debt                   | `python -m scripts.run.run_mypy`, `python -m scripts.run.run_ty`   | full strict lane can run without skip flags               |
| S2     | prose/doc strictness baseline debt | `python -m pre_commit run vale --all-files`, doc auto-block checks | prose/doc checks pass without baseline-only noise         |
| S3     | generated artifact freshness       | inventory/scorecard/weekly generators                              | generated docs and reports are stable under repeated runs |
| S4     | release lane parity                | `just ci-strict`                                                   | full strict local release gate passes end-to-end          |

Execution policy:

1. Keep S1-S4 in separate PR streams to avoid mixed rollback risk.
1. Merge only when each stream has explicit before/after evidence.
1. Re-run A1 after each stream merge to verify no regressions.

### C. Hard closure for accelerated program

Run in order:

1. `just ci-strict-fastlocal`
1. `just ci-strict`
1. `python -m scripts.run.run_ty`
1. `python -m scripts.maintenance.generate_governance_scorecard`
1. `python -m scripts.maintenance.generate_governance_weekly_report`
1. `python -m scripts.run.run_compliance_report --check`
1. `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit`
1. `python -m scripts.checks.check_doc_registry`
1. `python -m scripts.docs.generate_ssot_views --source filesystem --prune --check`

Accelerated program closure is valid only when:

1. Both strict lanes (`ci-strict-fastlocal`, `ci-strict`) pass without skip/break-glass fallback.
1. No generator-driven churn remains after a second immediate re-run.
1. No open assumption with `revisit=true` remains in evidence.

______________________________________________________________________

## Global Preflight

Run once at the beginning of each stage:

| Step  | Command                                                                          | Expected Result                          |
| ----- | -------------------------------------------------------------------------------- | ---------------------------------------- |
| PF-01 | `just ci-fast`                                                                   | fast local gate baseline passes          |
| PF-02 | `python -m scripts.checks.check_execution_boundary`                              | boundary markers and contracts are valid |
| PF-03 | `python -m scripts.checks.check_doc_registry`                                    | SSOT registry is complete and consistent |
| PF-04 | `python -m scripts.docs.generate_ssot_views --source filesystem --prune --check` | control-plane registry is in sync        |

______________________________________________________________________

## Stage `baseline_integrity` (Weeks 1-2)

| Step  | Command                                                                                     | Required Evidence                                               |
| ----- | ------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| BI-01 | `python -m scripts.run.run_policy --mode full --evidence-tag governance_baseline_integrity` | `var/evidence/governance_baseline_integrity/`                   |
| BI-02 | `python -m scripts.run.run_compliance_report`                                               | `var/reports/compliance/format-compliance.json`                 |
| BI-03 | `python -m scripts.checks.check_doc_naming --root docs/ssot`                                | successful stdout log                                           |
| BI-04 | `python -m scripts.checks.check_doc_registry`                                               | successful stdout log                                           |
| BI-05 | `python -m scripts.docs.generate_ssot_views --source filesystem --prune`                    | updated [`docs/_meta/registry.toml`](../../_meta/registry.toml) |
| BI-06 | `python -m scripts.docs.generate_ssot_views --source filesystem --prune --check`            | no sync delta reported                                          |

Exit criteria:

1. No unresolved policy or documentation drift findings.
1. Registry, naming, and compliance checks are green on default lanes.
1. Evidence directory and compliance report are present and reviewable.

______________________________________________________________________

## Stage `boundary_hardening` (Weeks 3-5)

| Step  | Command                                                                                     | Required Evidence                    |
| ----- | ------------------------------------------------------------------------------------------- | ------------------------------------ |
| BH-01 | `python -m scripts.checks.check_execution_boundary`                                         | successful stdout log                |
| BH-02 | `just ci-strict`                                                                            | strict CI local gate log             |
| BH-03 | `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present` | template parity check log            |
| BH-04 | `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit` | no `revisit=true` assumptions remain |

Exit criteria:

1. Boundary checks pass consistently without host-only bypass paths.
1. Strict CI lane passes with hosted template parity enabled.
1. No open assumption requiring revisit remains.

______________________________________________________________________

## Stage `drift_automation` (Weeks 6-8)

| Step  | Command                                                                          | Required Evidence                                                 |
| ----- | -------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| DA-01 | `python -m scripts.maintenance.generate_governance_scorecard`                    | `var/reports/governance/governance-scorecard.json` and `.md`      |
| DA-02 | `python -m scripts.maintenance.generate_governance_weekly_report`                | `var/reports/governance/section-governance-weekly.json` and `.md` |
| DA-03 | `python -m scripts.maintenance.format_migration_audit --check`                   | no blocking format migration drift                                |
| DA-04 | `python -m scripts.run.run_compliance_report --check`                            | compliance report freshness confirmed                             |
| DA-05 | `python -m scripts.docs.generate_ssot_views --source filesystem --prune --check` | control-plane registry remains synchronized                       |

Exit criteria:

1. Scorecard and weekly governance trends are produced on schedule.
1. Drift alerts are actionable and tracked through closure.
1. Compliance and registry checks remain stable under repeated runs.

______________________________________________________________________

## Stage `release_governance` (Weeks 9-12)

| Step  | Command                                                                                     | Required Evidence                           |
| ----- | ------------------------------------------------------------------------------------------- | ------------------------------------------- |
| RG-01 | `just ci-strict`                                                                            | strict release candidate gate log           |
| RG-02 | `python -m scripts.maintenance.generate_governance_scorecard`                               | current governance scorecard artifacts      |
| RG-03 | `python -m scripts.maintenance.generate_governance_weekly_report`                           | current weekly trend artifacts              |
| RG-04 | `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit` | no unresolved assumptions                   |
| RG-05 | `python -m scripts.checks.check_doc_registry`                                               | registry closure confirmation               |
| RG-06 | `python -m scripts.docs.generate_ssot_views --source filesystem --prune --check`            | final registry synchronization confirmation |

Exit criteria:

1. Release checklist items are all complete.
1. No blocking governance gap remains.
1. Evidence package is complete and auditable.

______________________________________________________________________

## Hard Closure Gate (No Residuals)

Run this sequence before declaring completion:

1. `just ci-strict`
1. `python -m scripts.maintenance.generate_governance_scorecard`
1. `python -m scripts.maintenance.generate_governance_weekly_report`
1. `python -m scripts.run.run_compliance_report --check`
1. `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit`
1. `python -m scripts.checks.check_doc_registry`
1. `python -m scripts.docs.generate_ssot_views --source filesystem --prune --check`

Closure is valid only when:

1. Every command exits successfully.
1. No open drift, assumption revisit, or registry mismatch remains.
1. Required artifacts exist in canonical report/evidence paths.

______________________________________________________________________

## Required Handoff Package

At closure, retain these artifacts:

1. `var/reports/governance/governance-scorecard.json`
1. `var/reports/governance/governance-scorecard.md`
1. `var/reports/governance/section-governance-weekly.json`
1. `var/reports/governance/section-governance-weekly.md`
1. `var/reports/compliance/format-compliance.json`
1. [`docs/operations/registry-guide.md`](../../operations/registry-guide.md)
1. [`docs/_meta/registry.toml`](../../_meta/registry.toml)

______________________________________________________________________

## Escalation and Re-open Rules

1. Any hard gate failure reopens the current stage immediately.
1. Fix policy source first, then runtime consumers, then orchestration surfaces.
1. Re-run the full hard closure gate after remediation.
