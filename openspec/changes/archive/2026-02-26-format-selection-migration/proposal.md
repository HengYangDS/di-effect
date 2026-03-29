---
id: CHG-20260226-format-selection-migration
status: accepted
owner: unassigned
date: 2026-02-26
summary: Migrated the test impact map and data map health overrides sample to TOML.
links:
  spec:
  decision:
ssot_refs: []
---

# Format Selection Migrations (TOML)

---

## Summary

- Migrated the test impact map and data map health overrides sample to TOML.
- Added TOML support for test impact and health overrides loaders.
- Hardened format selection checks against deprecated JSON inputs.
- Updated documentation references and inventory.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/ci/test-impact-map.toml](../../../../.config/ci/test-impact-map.toml)
- [scripts/run/run_changed_tests.py](../../../../scripts/run/run_changed_tests.py)
- [tools/data_map/scripts/generate_snapshot.py](../../../../tools/data_map/scripts/generate_snapshot.py)
- [examples/governance_and_quality/data_map_health_overrides.sample.toml](../../../../examples/governance_and_quality/data_map_health_overrides.sample.toml)
- [scripts/checks/check_format_selection.py](../../../../scripts/checks/check_format_selection.py)
- `docs/ssot/guides/reference/format-selection-guide.md`
- `docs/ssot/guides/reference/runbook-registry.md`
- `docs/ssot/guides/data-platform/governance-observability.md`
- `docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md`
- [tools/data_map/README.md](../../../../tools/data_map/README.md)

---

## Spec Delta

- Format selection inventory now documents the remaining JSON exceptions.

---

## Risks

- Invalid TOML now fails early in loaders that previously expected JSON.

---

## Validation

- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Replace `.config/ci/test-impact-map.json` with `.config/ci/test-impact-map.toml`.
- Replace `examples/governance_and_quality/data_map_health_overrides.sample.json` with the TOML
  sample.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
