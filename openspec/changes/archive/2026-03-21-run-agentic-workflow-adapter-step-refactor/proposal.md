---
id: CHG-20260321-run-agentic-workflow-adapter-step-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Deduplicate adapter-provider runtime command/step builders in run_agentic_workflow.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/run/run_agentic_workflow.py
---

# Run Agentic Workflow Adapter-Step Refactor

---

## Summary

Consolidated duplicated GitLab/YouTrack runtime builders into shared adapter helpers: autopilot
command, init step, and execution-step assembly.

---

## Why

Provider-specific runtime blocks had near-identical structures with only provider token changes.
Shared helpers reduce duplication and keep future provider updates consistent.

---

## Impacted Modules

- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)

---

## Spec Delta

No behavior change intended. Generated command arguments and required step flags remain equivalent.

---

## Risks

1. Provider token normalization errors could route commands to wrong report paths.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_run_agentic_workflow.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Re-expand provider-specific GitLab/YouTrack builders inline.
1. Remove the new adapter shared helpers.

---

## Migration Notes

No migration required; refactor is internal command-construction cleanup.

---

## Evidence

- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
