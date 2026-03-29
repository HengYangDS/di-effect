---
id: CHG-20260319-agentic-env-single-track-and-legacy-wording-reduction
status: accepted
owner: unassigned
date: 2026-03-19
summary: Remove legacy compatibility env mirrors from active workflow paths, align event ingestion to DI_EFFECT_AGENTIC_* context keys, and reduce residual legacy control-plane wording in active scripts.
links:
  spec:
  decision:
ssot_refs: []
---

# Agentic Env Single-Track And Legacy Wording Reduction

---

## Summary

- Removed `legacy context env aliases` compatibility environment export in `run_agentic_workflow`; active context now exports only `DI_EFFECT_AGENTIC_*`.
- Updated control-plane event normalization to read `DI_EFFECT_AGENTIC_*` keys and switched generated fallback trace prefix from `decp-*` to `agentic-*`.
- Cleaned residual active script wording from legacy-control-plane-centric phrasing to neutral control-plane naming.
- Removed transitional legacy runtime naming from the visual dashboard surface and kept only semantic keys (`runtime_tasks`, `feature_workspaces`).

---

## Why

- Enforce local-first decoupling target on active execution surfaces.
- Avoid dual-key context propagation that keeps legacy naming alive.
- Reduce terminology drift between runtime behavior and operator-facing script text.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_run_agentic_workflow.py tests/unit/scripts/test_run_destructive_refactor_lane.py tests/unit/scripts/test_discover_refactor_opportunities.py tests/unit/scripts/test_generate_agentic_visual_dashboard.py tests/unit/di_effect_cli/test_agents_core.py tests/unit/di_effect_cli/test_agents_commands.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [packages/di-effect-cli/src/di_effect_cli/agents/state/events.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/events.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [scripts/maintenance/run_destructive_refactor_lane.py](../../../../scripts/maintenance/run_destructive_refactor_lane.py)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/generate_agentic_visual_dashboard.py](../../../../scripts/maintenance/generate_agentic_visual_dashboard.py)
- [scripts/maintenance/skill_opportunity_runtime.py](../../../../scripts/maintenance/skill_opportunity_runtime.py)
- [scripts/maintenance/generate_agentic_visual_dashboard.py](../../../../scripts/maintenance/generate_agentic_visual_dashboard.py)
- [scripts/README.md](../../../../scripts/README.md)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)
- [tests/unit/scripts/test_generate_agentic_visual_dashboard.py](../../../../tests/unit/scripts/test_generate_agentic_visual_dashboard.py)

---

## Spec Delta

- None (active naming and env-contract cleanup).

---

## Risks

- Medium-low: external custom automation that still expects `legacy context env aliases` runtime context keys must migrate to `DI_EFFECT_AGENTIC_*`.

---

## Rollback

- Revert this commit and rerun policy/doc/test gates.

---

## Migration Notes

- `DI_EFFECT_AGENTIC_TRACE_ID`, `DI_EFFECT_AGENTIC_POLICY_PROFILE`, `DI_EFFECT_AGENTIC_EVIDENCE_TAG`, `DI_EFFECT_AGENTIC_MCP_PROFILE`, `DI_EFFECT_AGENTIC_WORK_PROVIDER`, and `DI_EFFECT_AGENTIC_RUNTIME_PROVIDER` are the supported workflow context keys.

---

## Evidence

- [var/reports/compliance/\*](../../../../var/reports/compliance)
- [var/artifacts/autonomy/process_lifecycle_audit.json](../../../../var/artifacts/autonomy/process_lifecycle_audit.json)
