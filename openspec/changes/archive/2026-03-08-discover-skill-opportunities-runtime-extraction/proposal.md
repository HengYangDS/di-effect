---
id: CHG-20260308-discover-skill-opportunities-runtime-extraction
status: accepted
owner: unassigned
date: 2026-03-08
summary: Split domain/runtime classification and scoring helper logic out of `scripts/maintenance/discover_skill_opportunities.py` into:.
links:
  spec:
  decision:
ssot_refs: []
---

# Discover Skill Opportunities Runtime Extraction

---

## Summary

- Split domain/runtime classification and scoring helper logic out of
  `scripts/maintenance/discover_skill_opportunities.py` into:

  - [scripts/maintenance/skill_opportunity_runtime.py](../../../../scripts/maintenance/skill_opportunity_runtime.py)

- Preserved compatibility by aliasing prior private helper names from the
  composition root module.

- Reduced `discover_skill_opportunities.py` from 1826 lines to 1131 lines
  (below the script hard module-size threshold).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/skill_opportunity_runtime.py](../../../../scripts/maintenance/skill_opportunity_runtime.py)
- [tests/unit/scripts/test_discover_skill_opportunities.py](../../../../tests/unit/scripts/test_discover_skill_opportunities.py)
- [tests/unit/scripts/test_check_opportunity_discovery_scope.py](../../../../tests/unit/scripts/test_check_opportunity_discovery_scope.py)

---

## Spec Delta

- Skill opportunity discovery now composes a dedicated runtime helper kernel:

  - Domain/path/text inference and dynamic domain normalization.
  - Confidence/novelty/ROI scoring heuristics and adaptive multipliers.
  - Sync-feedback and causality feedback normalization utilities.
  - Markdown report rendering support.

- Existing CLI semantics and test-facing private helper names remain stable
  through alias exports in the composition root.

---

## Risks

- None.

---

## Validation

- `python -m ruff check`

  - [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
  - [scripts/maintenance/skill_opportunity_runtime.py](../../../../scripts/maintenance/skill_opportunity_runtime.py)
  - [tests/unit/scripts/test_discover_skill_opportunities.py](../../../../tests/unit/scripts/test_discover_skill_opportunities.py)
  - [tests/unit/scripts/test_check_opportunity_discovery_scope.py](../../../../tests/unit/scripts/test_check_opportunity_discovery_scope.py)

- `pytest -q tests/unit/scripts/test_discover_skill_opportunities.py --no-cov`
- `pytest -q tests/unit/scripts/test_check_opportunity_discovery_scope.py --no-cov`
- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
