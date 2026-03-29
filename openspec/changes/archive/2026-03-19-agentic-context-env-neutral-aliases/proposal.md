---
id: CHG-20260319-agentic-context-env-neutral-aliases
status: accepted
owner: unassigned
date: 2026-03-19
summary: Export DI_EFFECT_AGENTIC_* context env aliases while retaining legacy compatibility keys.
links:
  spec:
  decision:
ssot_refs: []
---

# Agentic context env neutral aliases

---

## Summary

- Add `_export_workflow_context_env` in `run_agentic_workflow`.
- Export neutral context variables:
  `DI_EFFECT_AGENTIC_TRACE_ID/POLICY_PROFILE/EVIDENCE_TAG/MCP_PROFILE/WORK_PROVIDER/RUNTIME_PROVIDER`.

- Keep legacy `legacy context env aliases` keys mirrored for compatibility during migration window.
- Add unit coverage to assert neutral + legacy alias parity.

---

## Why

- Reduce legacy control-plane-specific naming in active execution context.
- Preserve backward compatibility for downstream scripts that still read `legacy context env aliases`.
- Support gradual migration toward provider-agnostic naming without behavioral regressions.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_run_agentic_workflow.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)

---

## Spec Delta

- None (context env naming and compatibility aliasing only).

---

## Risks

- Low: key export is additive; legacy keys remain unchanged.

---

## Rollback

- Remove `_export_workflow_context_env` wiring and restore direct `legacy context env aliases` assignments.

---

## Migration Notes

- Downstream integrations should migrate reads from `legacy context env aliases` to `DI_EFFECT_AGENTIC_*`.
- Legacy keys are retained temporarily for transition compatibility.

---

## Evidence

- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)
