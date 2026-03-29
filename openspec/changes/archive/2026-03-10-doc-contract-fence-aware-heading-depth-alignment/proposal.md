---
id: CHG-20260310-doc-contract-fence-aware-heading-depth
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Make DocOS contract heading detection fence-aware and align remaining real heading-depth violations to the ssot-strict H4 ceiling.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
  - docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
---

# Doc Contract Fence-Aware Heading Depth Alignment

---

## Summary

Updated DocOS contract checking to ignore fenced code blocks when counting markdown headings and
metadata fields, then fixed the remaining real heading-depth violations reported by batch-04.

---

## Why

The previous checker implementation treated `#` comments inside fenced code blocks as markdown
headings. This produced large volumes of false positives and obscured the small set of actual
contract violations that required content edits.

---

## Impacted Modules

- [scripts/checks/check_doc_contracts.py](../../../../scripts/checks/check_doc_contracts.py)
- [tests/unit/scripts/test_check_doc_contracts_fenced_blocks.py](../../../../tests/unit/scripts/test_check_doc_contracts_fenced_blocks.py)
- `docs/ssot/core/00/01_QUICK_START/04_1_WHY_THIS_FRAMEWORK.md`
- `docs/ssot/core/01/01_LAYERS_DSL/07_3_CONCURRENCY_MODEL.md`
- `docs/ssot/guides/perf/03_METRICS_AGGREGATION/04_API_reference.md`

---

## Spec Delta

1. Introduced fence-aware line iteration for contract checks.
1. Ensured heading and metadata extraction skip fenced blocks.
1. Aligned three real documents to the `ssot-strict` max heading depth (`H4`).

---

## Risks

- Existing docs that relied on over-deep heading structure are normalized and may need link-anchor
  review.

- If non-standard fence syntax is introduced, parser assumptions should be revalidated.

---

## Validation

- `python -m ruff check scripts/checks/check_doc_contracts.py tests/unit/scripts/test_check_doc_contracts_fenced_blocks.py`
- `python -m pytest --no-cov tests/unit/scripts/test_check_doc_contracts_fenced_blocks.py`
- `python -m scripts.run.run_docos_rollout --mode check --from batch-04 --to batch-04 --continue-on-error`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

Revert this change set as one unit to restore prior checker behavior and previous heading structure.

---

## Migration Notes

No runtime migration required. This is a governance-quality and documentation-structure correction.

---

## Evidence

- Batch-04 findings reduced from large false-positive volume to a minimal real set.
- After document updates, remaining contract depth violations are cleared under the same check flow.
