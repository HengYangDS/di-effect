# Format Compliance Governance

## Date

2026-02-26

---

## Summary

- Added format compliance reporting and pre-commit enforcement.
- Added CI artifacts for compliance reports.
- Introduced scaffold for TOML/YAML/JSON templates under policy guardrails.
- Set monthly + pre-release compliance audit cadence and local pre-commit expectation.

---

## Impacted Modules

- `scripts/run/run_compliance_report.py`
- `scripts/maintenance/scaffold_format_templates.py`
- `scripts/maintenance/autonomous_evolve.py`
- `docs/ssot/guides/reference/13_FORMAT_SELECTION_GUIDE.md`
- `.pre-commit-config.yaml`

---

## Spec Delta

- Format compliance reports are now a required output in policy and pre-commit.
- Format template scaffolding is standardized for repo configs.
- Compliance audits run monthly and pre-release; local pre-commit install is required.

---

## Risks

- Pre-commit hooks add time to commits; mitigate via changed-only policy gates.

---

## Validation

- `python -m scripts.run.run_policy --changed-only --log-json`
- `python -m scripts.run.run_changed_tests --evidence-tag format-audit-20260226-tests`

---

## Migration Notes

- None.
