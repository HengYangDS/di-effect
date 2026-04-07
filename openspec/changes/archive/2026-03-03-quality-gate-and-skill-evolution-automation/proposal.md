---
id: CHG-20260303-quality-gate-and-skill-evolution-automation
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added opportunity engine plumbing for docs optimization and maintenance workflows.
links:
  spec:
  decision:
ssot_refs: []
---

# Quality Gate And Skill Evolution Automation

---

## Summary

- Added opportunity engine plumbing for docs optimization and maintenance workflows.
- Expanded CI and docs scripts for cross-platform checks and Mermaid artifact lifecycle.
- Added skill evolution helper scripts and matching unit tests.
- Refreshed CI contract docs, checklists, and runbook references for local execution.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/opportunity_engine.py](../../../../scripts/maintenance/opportunity_engine.py)
- [scripts/maintenance/auto_optimize_docs.py](../../../../scripts/maintenance/auto_optimize_docs.py)
- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/style_opportunity_autopilot.py](../../../../scripts/maintenance/style_opportunity_autopilot.py)
- [scripts/checks/check_mermaid_render.py](../../../../scripts/checks/check_mermaid_render.py)
- [scripts/run/run_ci_pipeline.py](../../../../scripts/run/run_ci_pipeline.py)
- [tests/unit/scripts/\*](../../../../tests/unit/scripts)
- [skills/di-effect-quality-gate-triage/\*](../../../../skills/di-effect-quality-gate-triage)
- [skills/di-effect-skill-evolution-ops/\*](../../../../skills/di-effect-skill-evolution-ops)
- `docs/CI_CONTRACT.md`
- `docs/CI_EXECUTION_CHECKLIST.md`

---

## Spec Delta

- Added guidance and runnable assets for docs optimization opportunities.
- Extended CI/local quality gate contract and cross-platform validation behavior.

---

## Risks

- More automation steps can increase local workflow complexity.
- Cross-platform guidance can drift if scripts and docs are not synced together.

---

## Validation

- `python -m pytest -n0 tests/unit/scripts/test_check_config_layout.py`
  `tests/unit/scripts/test_check_mermaid_render.py`
  `tests/unit/scripts/test_run_agentic_mermaid_ci_gate.py`
  `tests/unit/scripts/test_run_agentic_mermaid_pipeline.py`
  `tests/unit/scripts/test_run_agentic_workflow.py`
  `tests/unit/scripts/test_run_ci_pipeline.py`
  `tests/unit/scripts/test_auto_optimize_docs.py`
  `tests/unit/scripts/test_check_cross_platform_compat.py`
  `tests/unit/scripts/test_discover_skill_opportunities.py`
  `tests/unit/scripts/test_harden_collaboration.py`
  `tests/unit/scripts/test_opportunity_engine.py`
  `tests/unit/scripts/test_run_doc_checks_fast.py`
  `tests/unit/scripts/test_style_opportunity_autopilot.py`
  `tests/unit/scripts/test_sync_skill_evolution_tasks.py -q --no-cov`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use `python -m scripts.run.run_ci_pipeline --mode full` for local parity checks.
- Re-run `python -m scripts.maintenance.discover_skill_opportunities` when docs
  or runbooks change significantly.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
