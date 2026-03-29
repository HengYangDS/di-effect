---
id: CHG-20260223-python-default-docs
status: accepted
owner: unassigned
date: 2026-02-23
summary: Updated docs and notebooks to reflect Python 3.12+ as the recommended default.
links:
  spec:
  decision:
ssot_refs: []
---

# Python Default Docs Update

---

## Summary

- Updated docs and notebooks to reflect Python 3.12+ as the recommended default.
- Clarified dataeng lock note to reference supported Python 3.9-3.11 for soda pinning.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [examples/CONTRIBUTING.md](../../../../examples/CONTRIBUTING.md)
- [examples/advanced_production/README.md](../../../../examples/advanced_production/README.md)
- [examples/data_fusion/README.md](../../../../examples/data_fusion/README.md)
- [examples/governance_and_quality/README.md](../../../../examples/governance_and_quality/README.md)
- [examples/notebooks/README.md](../../../../examples/notebooks/README.md)
- [examples/notebooks/quickstart/hello_di.ipynb](../../../../examples/notebooks/quickstart/hello_di.ipynb)
- [examples/notebooks/quickstart/result_patterns.ipynb](../../../../examples/notebooks/quickstart/result_patterns.ipynb)
- [.config/requirements/README.md](../../../../.config/requirements/README.md)

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- Docs-only update.

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Default Python guidance now aligns to 3.12+ while retaining 3.6-3.13 support range.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
