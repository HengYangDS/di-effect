---
id: CHG-20260321-cutover-stage-toggle-flag-helper-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Centralize environment-driven CLI toggle flag assembly in cutover stage rollout.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/maintenance/run_cutover_stage_rollout.py
---

# Cutover Stage Toggle-Flag Helper Refactor

---

## Summary

Introduced `_append_env_toggle_flag` and reused it when building stability, master-switch drill, and
master-switch snapshot command flags in `run_cutover_stage_rollout.py`.

---

## Why

The rollout stage command builder repeated the same bool-env branching pattern for multiple
true/false flag pairs. A shared helper keeps order and semantics consistent.

---

## Impacted Modules

- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)

---

## Spec Delta

No behavior change intended. Flag emission order and default semantics are preserved.

---

## Risks

1. Incorrect toggle helper wiring could invert one environment-controlled CLI flag.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_run_cutover_stage_rollout.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Revert to inline `_env_bool` branching for each command flag section.
1. Remove `_append_env_toggle_flag`.

---

## Migration Notes

No migration required; this is command-construction refactoring only.

---

## Evidence

- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
