---
id: CHG-20260321-work-tracking-description-builder-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Consolidate duplicated GitLab/YouTrack work-item description assembly into one shared helper.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py
---

# Work-Tracking Description Builder Refactor

---

## Summary

Extracted a shared `_build_work_item_description` helper and switched provider-specific wrappers
(`_build_gitlab_description`, `_build_youtrack_description`) to call it.

---

## Why

The two provider description builders contained near-identical logic and were drifting toward
duplicated maintenance burden.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)

---

## Spec Delta

No runtime behavior changes intended. The markdown description content remains structurally
equivalent; only construction logic is centralized.

---

## Risks

1. Shared helper regressions would affect both providers simultaneously.

---

## Validation

1. `python -m pytest tests/unit/di_effect_tooling/test_work_tracking_tasks.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore provider-specific description assembly directly inside `_build_gitlab_description` and
   `_build_youtrack_description`.

1. Remove `_build_work_item_description`.

---

## Migration Notes

No data or runtime migration required; this is internal code-structure cleanup only.

---

## Evidence

- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)
