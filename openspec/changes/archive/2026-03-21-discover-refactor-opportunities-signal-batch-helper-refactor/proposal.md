---
id: CHG-20260321-discover-refactor-opportunities-signal-batch-helper-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Share signal-batch merge and profile-signal domain wiring in opportunity discovery.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/maintenance/discover_refactor_opportunities.py
---

# Discover Refactor Opportunities Signal Batch Helper Refactor

---

## Summary

Refactored `discover_refactor_opportunities.py` to:

1. merge signal batches via one deterministic helper loop.
1. share profile-signal collector wiring for `classify_domain` and optional kwargs.

---

## Why

The file had repeated merge-call and collector-wiring patterns. Shared helpers reduce boilerplate
and keep future signal additions aligned.

---

## Impacted Modules

- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)

---

## Spec Delta

No ranking logic or scoring formulas changed. Opportunity synthesis behavior is preserved.

---

## Risks

1. Incorrect batch ordering could alter tie-break outcomes in aggregated scores.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_discover_refactor_opportunities.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore explicit `_merge_signals` calls in `_build_report`.
1. Restore direct `profile_signals.*` wrapper calls without shared helper.

---

## Migration Notes

No migration required. This is internal refactor-opportunity tooling cleanup.

---

## Evidence

- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
