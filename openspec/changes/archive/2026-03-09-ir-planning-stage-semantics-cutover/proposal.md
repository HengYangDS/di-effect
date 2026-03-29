---
id: CHG-20260309-ir-planning-stage-semantics-cutover
status: draft
owner: architecture-committee
date: 2026-03-09
summary: Replace opaque phase-number wording in IR execution planning with semantic stage naming, including stage-oriented file names, links, and evidence path conventions.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/01/01-ir-execution-plan.md
  - docs/ssot/planning/01/ir-execution-plan/02-2-stage-plan-month-1.md
  - docs/ssot/planning/01/ir-execution-plan/03-3-stage-0-1-implementation-tasks-and-footprint.md
  - docs/ssot/planning/01/ir-execution-plan/05-5-stage-2-6-detailed-plan.md
  - docs/ssot/planning/01/ir-execution-plan/06-6-stage-2-6-execution-breakdown.md
---

# IR Planning Stage Semantics Cutover

---

## Summary

Migrated IR planning documents from phase-number wording to semantic stage naming and aligned file
names and section links with the stage model.

---

## Why

- Opaque numeric phase labels in active planning surfaces were inconsistent with the stage-oriented
  governance model already used in control-plane documents.

- Semantic stage names improve readability for human reviewers and reduce ambiguity for multi-agent
  automation.

- File names should reflect current semantics, not historical rollout wording.

---

## Impacted Modules

- `docs/ssot/planning/01/01-ir-execution-plan.md`
- `docs/ssot/planning/01/ir-execution-plan/02-2-stage-plan-month-1.md`
- `docs/ssot/planning/01/ir-execution-plan/03-3-stage-0-1-implementation-tasks-and-footprint.md`
- `docs/ssot/planning/01/ir-execution-plan/04-4-cross-agent-coordination.md`
- `docs/ssot/planning/01/ir-execution-plan/05-5-stage-2-6-detailed-plan.md`
- `docs/ssot/planning/01/ir-execution-plan/06-6-stage-2-6-execution-breakdown.md`
- `docs/ssot/planning/01/ir-execution-plan/08-8-effort-risk-decisions-and-references.md`
- [scripts/checks/check_opaque_stage_markers.py](../../../../scripts/checks/check_opaque_stage_markers.py)

---

## Spec Delta

- IR planning file names under `planning/01/ir-execution-plan/` now use `STAGE` naming.
- Month-1 planning now references `foundation_pipeline_ir` and `foundation_query_ir_logical`.
- Post-month planning now references semantic stage ids: `adapter_enablement`,
  `governance_consistency`, `cross_language_canonicalization`, `manifest_migration`,
  `conformance_optimization`.

- Evidence path examples in planning docs now use `ir_stage_*` naming.

---

## Risks

- Existing bookmarks or external references to renamed `PHASE` files will break.
- Historical evidence directories may still use `ir_phase*` names, while planning now documents
  `ir_stage_*` for forward execution.

---

## Validation

- `python -m scripts.run.run_markdown_format --check docs/ssot/planning/01/01-ir-execution-plan.md`
  `docs/ssot/planning/01/ir-execution-plan/02-2-stage-plan-month-1.md`
  `docs/ssot/planning/01/ir-execution-plan/03-3-stage-0-1-implementation-tasks-and-footprint.md`
  `docs/ssot/planning/01/ir-execution-plan/04-4-cross-agent-coordination.md`
  `docs/ssot/planning/01/ir-execution-plan/05-5-stage-2-6-detailed-plan.md`
  `docs/ssot/planning/01/ir-execution-plan/06-6-stage-2-6-execution-breakdown.md`
  `docs/ssot/planning/01/ir-execution-plan/08-8-effort-risk-decisions-and-references.md`

- `python -m scripts.checks.check_opaque_stage_markers`
- `python -m scripts.checks.check_doc_registry`
- `python -m scripts.docs.generate_ssot_views --check`
- `python -m scripts.maintenance.run_cutover_stage_rollout --keep-going --env-file .config/env/tools/.env.tools.local`

---

## Rollback

- Revert this change set as one unit.
- Restore old `PHASE` file names and references if external link compatibility is required.

---

## Migration Notes

- This change is documentation-only and does not require data migration.
- Consumers with hardcoded `PHASE` links should update references to the new `STAGE` paths.

---

## Evidence

- Cutover rollout report: `var/artifacts/autonomy/cutover_stage_rollout_report.json`
