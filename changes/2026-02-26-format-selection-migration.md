# Format Selection Migrations (TOML)

## Date

2026-02-26

---

## Summary

- Migrated the test impact map and data map health overrides sample to TOML.
- Added TOML support for test impact and health overrides loaders.
- Hardened format selection checks against deprecated JSON inputs.
- Updated documentation references and inventory.

---

## Impacted Modules

- `.config/ci/test-impact-map.toml`
- `scripts/run/run_changed_tests.py`
- `tools/data_map/scripts/generate_snapshot.py`
- `examples/governance_and_quality/data_map_health_overrides.sample.toml`
- `scripts/checks/check_format_selection.py`
- `docs/ssot/guides/reference/13_FORMAT_SELECTION_GUIDE.md`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `docs/ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md`
- `docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md`
- `tools/data_map/README.md`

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

## Migration Notes

- Replace `.config/ci/test-impact-map.json` with `.config/ci/test-impact-map.toml`.
- Replace `examples/governance_and_quality/data_map_health_overrides.sample.json` with the TOML
  sample.
