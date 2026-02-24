# Architecture Governance Round

## Date

2026-02-24

---

## Summary

- Add LikeC4 package and runtime models.
- Add stdlib import-boundary enforcement.
- Add architecture graph and public API inventory runners.
- Add test impact mapping for script/tool changes.
- Extend pip-audit wrapper options for slow networks.

---

## Impacted Modules

- `.config/lint/python/import-linter.ini`
- `.config/ci/test-impact-map.json`
- `tools/likec4/models/di_effect_packages.c4`
- `tools/likec4/models/di_effect_runtime_path.c4`
- `scripts/run/run_architecture_graphs.py`
- `scripts/run/run_public_api_inventory.py`
- `scripts/run/run_changed_tests.py`
- `scripts/run/run_pip_audit.py`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`

---

## Spec Delta

- None (tooling alignment with SSOT dependency plan).

---

## Risks

- Low: new checks may surface latent dependency/import drift.

---

## Validation

- `python -m scripts.run.run_import_linter`
- `python -m scripts.run.run_architecture_graphs`
- `python -m scripts.run.run_public_api_inventory`
- `python -m scripts.run.run_pip_audit --timeout 300 --progress-spinner off` (timed out)

---

## Migration Notes

- None.
