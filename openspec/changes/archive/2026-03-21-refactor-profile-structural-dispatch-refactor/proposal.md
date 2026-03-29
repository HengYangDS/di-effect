---
id: CHG-20260321-refactor-profile-structural-dispatch-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Centralize structural-signal collector dispatch in refactor profile signal module.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/maintenance/refactor_profile_signals.py
---

# Refactor Profile Structural Dispatch Refactor

---

## Summary

Introduced `_collect_structural_family_signals` and routed the DRY/semantic-clone/SOLID/shim wrapper
collectors through it.

---

## Why

Multiple wrapper collectors repeated identical one-line dispatch logic into
`refactor_structural_signals`. Centralizing dispatch keeps wrapper behavior consistent.

---

## Impacted Modules

- [scripts/maintenance/refactor_profile_signals.py](../../../../scripts/maintenance/refactor_profile_signals.py)

---

## Spec Delta

No behavior change expected. Existing wrapper entry points and returned signal schemas are
preserved.

---

## Risks

1. Collector-name typo in dispatch mapping could suppress one signal family.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_discover_refactor_opportunities.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Revert wrappers to direct calls on `structural_signals`.
1. Remove `_collect_structural_family_signals`.

---

## Migration Notes

No migration needed; this is internal helper consolidation.

---

## Evidence

- [scripts/maintenance/refactor_profile_signals.py](../../../../scripts/maintenance/refactor_profile_signals.py)
