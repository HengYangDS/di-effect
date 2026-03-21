---
id: CHG-20260309-ir-planning-stage-semantics-cutover
status: withdrawn
owner: architecture-committee
date: 2026-03-09
summary: Replace opaque phase-number wording in IR execution planning with semantic stage naming, including stage-oriented file names, links, and evidence path conventions.
links:
  spec: openspec/specs/active/0007-enterprise-agentic-collaboration-platform.md
  decision: openspec/decisions/active/0006-enterprise-agentic-control-plane.md
ssot_refs:
  - docs/ssot/planning/01/01_IR_EXECUTION_PLAN.md
  - docs/ssot/planning/01/01_IR_EXECUTION_PLAN/02_2_STAGE_PLAN_MONTH_1.md
  - docs/ssot/planning/01/01_IR_EXECUTION_PLAN/03_3_STAGE_0_1_IMPLEMENTATION_TASKS_AND_FOOTPRINT.md
  - docs/ssot/planning/01/01_IR_EXECUTION_PLAN/05_5_STAGE_2_6_DETAILED_PLAN.md
  - docs/ssot/planning/01/01_IR_EXECUTION_PLAN/06_6_STAGE_2_6_EXECUTION_BREAKDOWN.md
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

- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN.md`
- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/02_2_STAGE_PLAN_MONTH_1.md`
- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/03_3_STAGE_0_1_IMPLEMENTATION_TASKS_AND_FOOTPRINT.md`
- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/04_4_CROSS_AGENT_COORDINATION.md`
- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/05_5_STAGE_2_6_DETAILED_PLAN.md`
- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/06_6_STAGE_2_6_EXECUTION_BREAKDOWN.md`
- `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/08_8_EFFORT_RISK_DECISIONS_AND_REFERENCES.md`
- `scripts/checks/check_opaque_stage_markers.py`

---

## Spec Delta

- IR planning file names under `planning/01/01_IR_EXECUTION_PLAN/` now use `STAGE` naming.
- Month-1 planning now references `foundation_pipeline_ir` and `foundation_query_ir_logical`.
- Post-month planning now references semantic stage ids:
  `adapter_enablement`, `governance_consistency`, `cross_language_canonicalization`,
  `manifest_migration`, `conformance_optimization`.
- Evidence path examples in planning docs now use `ir_stage_*` naming.

---

## Risks

- Existing bookmarks or external references to renamed `PHASE` files will break.
- Historical evidence directories may still use `ir_phase*` names, while planning now documents
  `ir_stage_*` for forward execution.

---

## Validation

- `python -m scripts.run.run_markdown_format --check docs/ssot/planning/01/01_IR_EXECUTION_PLAN.md`
  `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/02_2_STAGE_PLAN_MONTH_1.md`
  `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/03_3_STAGE_0_1_IMPLEMENTATION_TASKS_AND_FOOTPRINT.md`
  `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/04_4_CROSS_AGENT_COORDINATION.md`
  `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/05_5_STAGE_2_6_DETAILED_PLAN.md`
  `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/06_6_STAGE_2_6_EXECUTION_BREAKDOWN.md`
  `docs/ssot/planning/01/01_IR_EXECUTION_PLAN/08_8_EFFORT_RISK_DECISIONS_AND_REFERENCES.md`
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

- Cutover rollout report:
  `var/artifacts/autonomy/cutover_stage_rollout_report.json`
