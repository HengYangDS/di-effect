---
id: CHG-20260303-agentic-mermaid-pipeline
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added scripts.run.run_agentic_mermaid_pipeline for end-to-end Mermaid optimization, including workflow run, manifest-driven override planning, optional auto-apply, and quality-gate checks.
links:
  spec:
  decision:
ssot_refs: []
---

# Add Agentic Mermaid Pipeline and CI Gate Wiring

---

## Summary

- Added `scripts.run.run_agentic_mermaid_pipeline` for end-to-end Mermaid optimization:
  workflow run, manifest-driven override planning, optional auto-apply, and quality-gate checks.

- Extended diagram workflow outputs with replacement-manifest generation that maps best SVG artifacts
  back to source markdown Mermaid block coordinates.

- Added CI validation stage for the agentic Mermaid dry-run gate and synced CLI inventory/completions.
- Updated design/runbook/docs references and added focused unit tests for new behavior.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.gitlab-ci.yml](../../../../.gitlab-ci.yml)
- [.githooks/commit-msg](../../../../.githooks/commit-msg)
- [docs/README.md](../../../../docs/README.md)
- `docs/ssot/core/00/00_STATUS.md`
- `docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE/04_2_MERMAID_DIAGRAM_RULES.md`
- `docs/ssot/guides/reference/runbook-registry.md`
- [docs/\_generated/all_docs.rst](../../../../docs/_generated/all_docs.rst)
- [scripts/README.md](../../../../scripts/README.md)
- [scripts/run/run_diagram_design_workflow.py](../../../../scripts/run/run_diagram_design_workflow.py)
- [scripts/run/run_mermaid_layout_compare.py](../../../../scripts/run/run_mermaid_layout_compare.py)
- [scripts/run/run_agentic_mermaid_pipeline.py](../../../../scripts/run/run_agentic_mermaid_pipeline.py)
- [scripts/sync/sync_format_selection_guide.py](../../../../scripts/sync/sync_format_selection_guide.py)
- [tests/unit/scripts/test_run_diagram_design_workflow.py](../../../../tests/unit/scripts/test_run_diagram_design_workflow.py)
- [tests/unit/scripts/test_run_mermaid_layout_compare.py](../../../../tests/unit/scripts/test_run_mermaid_layout_compare.py)
- [tests/unit/scripts/test_run_agentic_mermaid_pipeline.py](../../../../tests/unit/scripts/test_run_agentic_mermaid_pipeline.py)
- [tests/unit/scripts/test_sync_format_selection_guide_metadata.py](../../../../tests/unit/scripts/test_sync_format_selection_guide_metadata.py)

---

## Spec Delta

- Added automated Mermaid optimization workflow and CI enforcement path for docs/examples/README
  rendering quality with manifest-backed source mapping.

---

## Risks

- None.

---

## Validation

- `python -m pytest tests/unit/scripts/test_run_diagram_design_workflow.py`
  `tests/unit/scripts/test_run_mermaid_layout_compare.py`
  `tests/unit/scripts/test_run_agentic_mermaid_pipeline.py`
  `tests/unit/scripts/test_sync_format_selection_guide_metadata.py -q --no-cov`

- `python -m scripts.sync.sync_cli_inventory`
- `python -m scripts.generate.generate_completions`
- `python -m scripts.run.run_policy --mode fast`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
