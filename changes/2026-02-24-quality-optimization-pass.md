# Quality Optimization Pass

## Date

2026-02-24

---

## Summary

- Stabilized coverage fail-under checks with an epsilon tolerance in un_tests.
- Added env-driven slow-test reporting and coverage tolerance knobs.
- Added changed-only skips for architecture graph and public API inventory tooling.
- Improved CSV option docstrings and reduced pydoclint baseline entries.
- Added/extended compat tests to cover optional parsing and fallback import paths.

---

## Impacted Modules

- scripts/run/run_tests.py
- scripts/run/run_changed_tests.py
- scripts/run/run_matrix_tests.py
- scripts/\_shared/\_run_tests_args.py
- scripts/run/run_architecture_graphs.py
- scripts/run/run_public_api_inventory.py
- packages/di-effect-data/src/di_effect_data/csv_options.py
- rules/lint/baselines/pydoclint-baseline.json
- tests/unit/di_effect_compat/test_optional.py
- tests/unit/di_effect_compat/test_metadata.py
- tests/unit/di_effect_compat/test_zoneinfo.py
- tests/unit/di_effect_stdlib/test_logging_formatting.py
- docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md
- .config/ci/github-actions.yml.template
- .config/ci/gitlab-ci.yml.template
- .config/ci/README.md

---

## Spec Delta

- None.

---

## Notes

- `un_tests` now enforces coverage thresholds after pytest using XML + epsilon tolerance.
- `un_architecture_graphs` and `un_public_api_inventory` support `--changed-only` with
  `--base`/`--head`.
- New env flags: `DI_EFFECT_TEST_DURATIONS`, `DI_EFFECT_COV_EPSILON`.

---

## Risks

- Low; coverage enforcement moved to post-run logic.
- Changed-only skips reduce unnecessary work when no relevant changes are detected.

---

## Validation

```powershell
python -m scripts.run.run_policy
python -m pytest -q -o addopts= `
  tests/unit/di_effect_compat/test_optional.py `
  tests/unit/di_effect_compat/test_metadata.py `
  tests/unit/di_effect_compat/test_zoneinfo.py `
  tests/unit/di_effect_stdlib/test_logging_formatting.py
```

---

## Migration Notes

- None.
