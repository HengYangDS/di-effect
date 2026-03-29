---
id: CHG-20260321-skill-opportunity-feedback-bucket-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Consolidate repeated sync/causality feedback bucket normalization logic into shared helpers.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/maintenance/tune_skill_opportunity_weights.py
---

# Skill Opportunity Feedback Bucket Refactor

---

## Summary

Introduced shared helpers for extracting `overall` and `domains` feedback buckets and rewired
sync/causality wrapper functions to reuse them.

---

## Why

`_sync_*` and `_causality_*` normalization functions duplicated the same control flow, increasing
maintenance noise and review load.

---

## Impacted Modules

- [scripts/maintenance/tune_skill_opportunity_weights.py](../../../../scripts/maintenance/tune_skill_opportunity_weights.py)

---

## Spec Delta

No behavior change expected. Returned payload shape and filtering semantics remain unchanged.

---

## Risks

1. Shared helper logic errors could affect both sync and causality paths.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_tune_skill_opportunity_weights.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Re-inline normalization logic back into `_sync_feedback_*` and `_causality_feedback_*`.
1. Remove `_feedback_overall_bucket` and `_feedback_domain_buckets`.

---

## Migration Notes

No migration required; this is a no-behavior-change refactor for helper reuse.

---

## Evidence

- [scripts/maintenance/tune_skill_opportunity_weights.py](../../../../scripts/maintenance/tune_skill_opportunity_weights.py)
