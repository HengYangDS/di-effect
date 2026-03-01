# Dev -> Master Sync and Quality Trend Gates

## Date

2026-03-01

---

## Summary

- Added GitLab CI pipeline to gate dev -> master sync on quality checks, compliance, and fast tests.
- Added quality trend recorder for lint/doc/layout gates with artifact outputs.
- Consolidated ACP-2 legacy shim exports via shared helper.
- Blocked legacy markdownlint config names in markdown lint check.

---

## Impacted Modules

- `.gitlab-ci.yml`
- `scripts/maintenance/record_quality_trends.py`
- `scripts/git/fast_forward_master.py`
- `scripts/checks/check_markdown_lint.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/_legacy_shim.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/config.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/identity.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/time.py`
- `docs/ssot/guides/reference/runbooks/09_MAKEFILE_AND_CI.md`
- `docs/ssot/guides/reference/08_CODE_QUALITY_REPORT.md`
- `docs/ssot/guides/reference/06_REPO_LAYOUT.md`
- `docs/CONTRIBUTING.md`

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_compliance_report`
- `python -m scripts.sync.update_design_doc_counts`
