---
id: CHG-20260308-p1-p2-doc-first-implementation-pack
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Publish the docs-first P1/P2 implementation pack with provider-boundary and single-master control-plane lock contracts.
links:
  decision: decisions/0007-provider-boundary-and-single-master-enforcement.md
  spec: specs/0008-provider-boundary-and-control-plane-lock.md
ssot_refs:
  - docs/ssot/planning/02/07_P1_PROVIDER_BOUNDARY_PRODUCTIONIZATION_PLAN.md
  - docs/ssot/planning/02/08_P2_GITLAB_FIRST_CONTROL_PLANE_LOCK_PLAN.md
  - docs/ssot/planning/02/09_P1_P2_ACCEPTANCE_GATE_CATALOG.md
  - docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md
---

# P1/P2 Docs-First Implementation Pack

---

## Summary

This change publishes the phase-ready documentation baseline for P1 and P2 so unattended execution
can proceed with explicit gates, objective evidence requirements, and recoverable checkpoints.

---

## Why

- P1 and P2 require sharper contracts than high-level roadmap statements.
- Provider boundary and single-master lock must be auditable before further runtime/code rollout.
- Cross-dialog execution requires durable phase evidence and stop conditions.

---

## Impacted Modules

- `specs/`
- `decisions/`
- `changes/`
- `docs/ssot/planning/02/`
- `docs/ssot/REGISTRY.md`
- `docs/ssot/_meta/registry.toml`

---

## Spec Delta

- Adds `SPEC-0008` with P1/P2 phase contracts, interfaces, and acceptance criteria.
- Adds `DEC-0007` to formalize provider-boundary and single-master enforcement.
- Adds three SSOT planning docs for P1 execution, P2 execution, and gate catalog.

---

## Risks

- Inconsistent adoption can create divergence between roadmap intent and phase execution.
- If gate evidence is incomplete, phase closure quality will degrade.

---

## Validation

- `python -m scripts.checks.check_doc_registry`
- `python -m scripts.checks.check_markdown_structure`
- `python -m scripts.checks.check_spec_deltas`
- `python -m scripts.checks.check_policy_ssot_guard`
- `python -m scripts.run.run_doc_checks_fast`

---

## Migration Notes

- This is a docs-first baseline and does not yet declare P1/P2 phase completion.
- Subsequent implementation/code work must link back to this change package.

---

## Evidence

- New OpenSpec artifacts:
  - `specs/0008-provider-boundary-and-control-plane-lock.md`
  - `decisions/0007-provider-boundary-and-single-master-enforcement.md`
  - `changes/2026-03-08-p1-p2-doc-first-implementation-pack.md`
- New SSOT planning artifacts:
  - `docs/ssot/planning/02/07_P1_PROVIDER_BOUNDARY_PRODUCTIONIZATION_PLAN.md`
  - `docs/ssot/planning/02/08_P2_GITLAB_FIRST_CONTROL_PLANE_LOCK_PLAN.md`
  - `docs/ssot/planning/02/09_P1_P2_ACCEPTANCE_GATE_CATALOG.md`
- Updated indexes/registry:
  - `docs/ssot/planning/02/README.md`
  - `docs/ssot/planning/README.md`
  - `docs/ssot/REGISTRY.md`
  - `docs/ssot/_meta/registry.toml`

---

## Rollback

- Revert this change set as one unit.
- Do not partially retain registry entries without corresponding documents.
