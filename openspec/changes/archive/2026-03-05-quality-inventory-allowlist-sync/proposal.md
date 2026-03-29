---
id: CHG-20260305-quality-inventory-allowlist-sync
status: accepted
owner: unassigned
date: 2026-03-05
summary: Added governance and quality-inventory JSON artifacts to the format-selection guide allowlist metadata to keep policy sync checks deterministic.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-05 Quality Inventory Allowlist Sync

---

## Summary

- Added governance and quality-inventory JSON artifacts to the format-selection
  guide allowlist metadata to keep policy sync checks deterministic.

- Synced quality inventory, completion artifacts, docs toctree, and governance
  mapping after introducing the quality-tool inventory generator.

- Completed policy wiring updates and tests so non-Markdown file governance and
  section-quality controls remain enforceable in full gate execution.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m pytest --no-cov -q`:

```bash
python -m pytest --no-cov -q \
  tests/unit/di_effect_tooling/test_doc_anchors_policy.py \
  tests/unit/di_effect_tooling/test_doc_native_markdown_policy.py \
  tests/unit/di_effect_tooling/test_package_metadata_policy.py \
  tests/unit/scripts/test_check_config_layout.py \
  tests/unit/scripts/test_generate_quality_tool_inventory.py
```

- `python -m scripts.run.run_policy --mode full`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
