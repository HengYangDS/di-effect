---
id: CHG-20260224-quality-optimization-pass
status: accepted
owner: unassigned
date: 2026-02-24
summary: Stabilized coverage fail-under checks with an epsilon tolerance in un_tests.
links:
  spec:
  decision:
ssot_refs: []
---

# Quality Optimization Pass

---

## Summary

- Stabilized coverage fail-under checks with an epsilon tolerance in un_tests.
- Added env-driven slow-test reporting and coverage tolerance knobs.
- Added changed-only skips for architecture graph and public API inventory tooling.
- Added docs-changed-only scoping for policy Markdown checks.
- Scoped markdownlint config to honor targeted Markdown paths.
- Added policy gate timing summary and CLI smoke timing report with tuned defaults.
- Added changed-only support for pip-audit and Vale runs.
- Mypy now scopes to changed package files during changed-only policy runs.
- Improved CSV option docstrings and reduced pydoclint baseline entries.
- Added/extended compat tests to cover optional parsing and fallback import paths.

**From Notes:**

- `un_tests` now enforces coverage thresholds after pytest using XML + epsilon tolerance.
- `un_architecture_graphs` and `un_public_api_inventory` support `--changed-only` with
  `--base`/`--head`.

- `run_pip_audit` and `run_vale` support `--changed-only` and diff refs.
- New env flags: `DI_EFFECT_TEST_DURATIONS`, `DI_EFFECT_COV_EPSILON`.
- New env flag: `DI_EFFECT_POLICY_DOCS_CHANGED_ONLY` (`--docs-changed-only`).
- Markdown linting now writes a scoped config when paths are provided.
- Policy runs now emit a total + slowest-step timing summary.
- CLI smoke now emits per-command timing with a slowest list.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_tests.py](../../../../scripts/run/run_tests.py)
- [scripts/run/run_changed_tests.py](../../../../scripts/run/run_changed_tests.py)
- [scripts/run/run_matrix_tests.py](../../../../scripts/run/run_matrix_tests.py)
- scripts/\_shared/\_run_tests_args.py
- [scripts/run/run_architecture_graphs.py](../../../../scripts/run/run_architecture_graphs.py)
- [scripts/run/run_public_api_inventory.py](../../../../scripts/run/run_public_api_inventory.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/checks/check_cli_smoke.py](../../../../scripts/checks/check_cli_smoke.py)
- [scripts/run/run_pip_audit.py](../../../../scripts/run/run_pip_audit.py)
- [scripts/run/run_vale.py](../../../../scripts/run/run_vale.py)
- [scripts/checks/check_markdown_lint.py](../../../../scripts/checks/check_markdown_lint.py)
- [packages/di-effect-data/src/di_effect_data/csv_options.py](../../../../packages/di-effect-data/src/di_effect_data/csv_options.py)
- rules/lint/baselines/pydoclint-baseline.json
- [tests/unit/di_effect_compat/test_optional.py](../../../../tests/unit/di_effect_compat/test_optional.py)
- [tests/unit/di_effect_compat/test_metadata.py](../../../../tests/unit/di_effect_compat/test_metadata.py)
- [tests/unit/di_effect_compat/test_zoneinfo.py](../../../../tests/unit/di_effect_compat/test_zoneinfo.py)
- [tests/unit/di_effect_stdlib/test_logging_formatting.py](../../../../tests/unit/di_effect_stdlib/test_logging_formatting.py)
- docs/ssot/guides/reference/runbook-registry.md
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- [.config/ci/README.md](../../../../.config/ci/README.md)

---

## Spec Delta

- `run_pip_audit` and `run_vale` accept `--changed-only` with `--base`/`--head`.

---

## Risks

- Low; coverage enforcement moved to post-run logic.
- Changed-only skips reduce unnecessary work when no relevant changes are detected.

---

## Validation

- `python -m scripts.run.run_policy`
- `python -m scripts.checks.check_cli_smoke`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
