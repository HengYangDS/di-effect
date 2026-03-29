---
id: CHG-20260305-quality-inventory-governance-sync
status: accepted
owner: unassigned
date: 2026-03-05
summary: Externalized quality-inventory scheduling and artifact paths into repository governance policy configuration.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-05 Quality Inventory Governance Sync

---

## Summary

- Externalized quality-inventory scheduling and artifact paths into repository
  governance policy configuration.

- Added and wired package-metadata policy loader so package metadata checks no
  longer rely on hardcoded canonical source assumptions.

- Synced SSOT registry and runbook registry to include new governance operating
  model and quality tooling inventory artifacts.

**From Scope:**

- New code paths:

  - `di_effect_tooling.repo.package_metadata_policy`
  - [scripts/generate/generate_quality_tool_inventory.py](../../../../scripts/generate/generate_quality_tool_inventory.py)

- Updated policy/config wiring:

  - [.config/tooling/repo/config_layout.toml](../../../../.config/tooling/repo/config_layout.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [scripts/checks/check_doc_anchors.py](../../../../scripts/checks/check_doc_anchors.py)
  - [scripts/checks/check_doc_native_markdown.py](../../../../scripts/checks/check_doc_native_markdown.py)
  - [scripts/checks/check_package_metadata.py](../../../../scripts/checks/check_package_metadata.py)

- Synced artifacts and docs:

  - [docs/\_generated/quality_tooling_inventory.md](../../../../docs/_generated/quality_tooling_inventory.md)
  - [var/reports/quality/quality_tooling_inventory.json](../../../../var/reports/quality/quality_tooling_inventory.json)
  - `docs/ssot/_meta/registry.toml`
  - `docs/ssot/guides/reference/runbook-registry.md`
  - `docs/ssot/guides/reference/repo-governance-operating-model.md`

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

- `python -m ruff check scripts/generate/generate_quality_tool_inventory.py tests/unit/scripts/test_generate_quality_tool_inventory.py`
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
