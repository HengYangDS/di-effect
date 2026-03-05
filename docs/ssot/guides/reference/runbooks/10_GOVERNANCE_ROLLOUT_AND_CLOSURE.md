# Runbook: Governance Rollout + Closure

- **Status**: Active
- **Last Updated**: 2026-03-05
- **Reference map**: [Runbooks Index](../README.md)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## Purpose

Execute the repository governance program as an operational system with explicit phase gates,
evidence outputs, and hard closure rules.

This runbook is the implementation surface for the 12-week governance plan and defines how to
finish with zero unresolved governance residuals.

---

## Runtime Prerequisites

1. Docker engine is running for Docker-first gate steps (`just ci-fast`, `just ci-strict`).
1. `just` and Python tooling are available in the active environment.
1. Break-glass host execution requires explicit approval and recorded evidence.

---

## Zero-Residual Contract

1. A phase is open until every listed command succeeds and every exit criterion is satisfied.
1. Any failed gate reopens the active phase.
1. Break-glass host execution is emergency-only and must be recorded in evidence.
1. Release readiness is blocked when unresolved governance findings exist.

---

## Program Timeline

| Phase | Window | Objective | Hard Exit Gate |
|---|---|---|---|
| Phase 1 | Weeks 1-2 | baseline integrity and reproducibility | policy, registry, and compliance checks pass without drift |
| Phase 2 | Weeks 3-5 | boundary hardening and parity enforcement | Docker-first boundary checks and strict CI lane pass |
| Phase 3 | Weeks 6-8 | drift automation and trend visibility | governance scorecard and weekly trend reports are stable |
| Phase 4 | Weeks 9-12 | release governance contract | release checklist passes with auditable evidence package |

---

## Global Preflight

Run once at the beginning of each phase:

| Step | Command | Expected Result |
|---|---|---|
| PF-01 | `just ci-fast` | fast local gate baseline passes |
| PF-02 | `python -m scripts.checks.check_execution_boundary` | boundary markers and contracts are valid |
| PF-03 | `python -m scripts.checks.check_doc_registry` | SSOT registry is complete and consistent |
| PF-04 | `python -m scripts.docs.generate_ssot_views --check` | control-plane registry is in sync |

---

## Phase 1: Baseline Integrity (Weeks 1-2)

| Step | Command | Required Evidence |
|---|---|---|
| P1-01 | `python -m scripts.run.run_policy --mode full --evidence-tag governance_phase1` | `var/evidence/governance_phase1/` |
| P1-02 | `python -m scripts.run.run_compliance_report` | `var/reports/compliance/format-compliance.json` |
| P1-03 | `python -m scripts.checks.check_doc_naming --root docs/ssot` | successful stdout log |
| P1-04 | `python -m scripts.checks.check_doc_registry` | successful stdout log |
| P1-05 | `python -m scripts.docs.generate_ssot_views` | updated `docs/ssot/_meta/registry.toml` |
| P1-06 | `python -m scripts.docs.generate_ssot_views --check` | no sync delta reported |

Exit criteria:

1. No unresolved policy or documentation drift findings.
1. Registry, naming, and compliance checks are green on default lanes.
1. Evidence directory and compliance report are present and reviewable.

---

## Phase 2: Boundary Hardening (Weeks 3-5)

| Step | Command | Required Evidence |
|---|---|---|
| P2-01 | `python -m scripts.checks.check_execution_boundary` | successful stdout log |
| P2-02 | `just ci-strict` | strict CI local gate log |
| P2-03 | `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present` | template parity check log |
| P2-04 | `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit` | no `revisit=true` assumptions remain |

Exit criteria:

1. Boundary checks pass consistently without host-only bypass paths.
1. Strict CI lane passes with hosted template parity enabled.
1. No open assumption requiring revisit remains.

---

## Phase 3: Drift Automation (Weeks 6-8)

| Step | Command | Required Evidence |
|---|---|---|
| P3-01 | `python -m scripts.maintenance.generate_governance_scorecard` | `var/reports/governance/governance-scorecard.json` and `.md` |
| P3-02 | `python -m scripts.maintenance.generate_governance_weekly_report` | `var/reports/governance/section-governance-weekly.json` and `.md` |
| P3-03 | `python -m scripts.maintenance.format_migration_audit --check` | no blocking format migration drift |
| P3-04 | `python -m scripts.run.run_compliance_report --check` | compliance report freshness confirmed |
| P3-05 | `python -m scripts.docs.generate_ssot_views --check` | control-plane registry remains synchronized |

Exit criteria:

1. Scorecard and weekly governance trends are produced on schedule.
1. Drift alerts are actionable and tracked through closure.
1. Compliance and registry checks remain stable under repeated runs.

---

## Phase 4: Release Governance (Weeks 9-12)

| Step | Command | Required Evidence |
|---|---|---|
| P4-01 | `just ci-strict` | strict release candidate gate log |
| P4-02 | `python -m scripts.maintenance.generate_governance_scorecard` | current governance scorecard artifacts |
| P4-03 | `python -m scripts.maintenance.generate_governance_weekly_report` | current weekly trend artifacts |
| P4-04 | `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit` | no unresolved assumptions |
| P4-05 | `python -m scripts.checks.check_doc_registry` | registry closure confirmation |
| P4-06 | `python -m scripts.docs.generate_ssot_views --check` | final registry synchronization confirmation |

Exit criteria:

1. Release checklist items are all complete.
1. No blocking governance gap remains.
1. Evidence package is complete and auditable.

---

## Hard Closure Gate (No Residuals)

Run this sequence before declaring completion:

1. `just ci-strict`
1. `python -m scripts.maintenance.generate_governance_scorecard`
1. `python -m scripts.maintenance.generate_governance_weekly_report`
1. `python -m scripts.run.run_compliance_report --check`
1. `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit`
1. `python -m scripts.checks.check_doc_registry`
1. `python -m scripts.docs.generate_ssot_views --check`

Closure is valid only when:

1. Every command exits successfully.
1. No open drift, assumption revisit, or registry mismatch remains.
1. Required artifacts exist in canonical report/evidence paths.

---

## Required Handoff Package

At closure, retain these artifacts:

1. `var/reports/governance/governance-scorecard.json`
1. `var/reports/governance/governance-scorecard.md`
1. `var/reports/governance/section-governance-weekly.json`
1. `var/reports/governance/section-governance-weekly.md`
1. `var/reports/compliance/format-compliance.json`
1. `docs/ssot/REGISTRY.md`
1. `docs/ssot/_meta/registry.toml`

---

## Escalation and Re-open Rules

1. Any hard gate failure reopens the current phase immediately.
1. Fix policy source first, then runtime consumers, then orchestration surfaces.
1. Re-run the full hard closure gate after remediation.
