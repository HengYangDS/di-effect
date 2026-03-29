---
id: CHG-20260321-discover-skill-opportunities-hit-accumulator-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Deduplicate repeated hit-count accumulation and sampling in skill opportunity signal application.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/maintenance/discover_skill_opportunities.py
---

# Discover Skill Opportunities Hit-Accumulator Refactor

---

## Summary

Added `_accumulate_signal_hits` and reused it in sync-pressure and causality signal application
paths to replace repeated counter-update plus sample-append logic.

---

## Why

Several signal branches had copy/paste increments and sample logging with only key/prefix changes.
Shared accumulation improves consistency and reduces maintenance noise.

---

## Impacted Modules

- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)

---

## Spec Delta

No behavior change expected. Counters and samples remain equivalent for positive hit values.

---

## Risks

1. Shared helper misuse could skip sample records for one signal dimension.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_discover_skill_opportunities.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore inline per-branch hit accumulation in sync-pressure and causality functions.
1. Remove `_accumulate_signal_hits`.

---

## Migration Notes

No migration needed; this is internal scoring-signal refactoring.

---

## Evidence

- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
