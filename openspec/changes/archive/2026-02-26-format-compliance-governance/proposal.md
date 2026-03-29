---
id: CHG-20260226-format-compliance-governance
status: accepted
owner: unassigned
date: 2026-02-26
summary: Added format compliance reporting and pre-commit enforcement.
links:
  spec:
  decision:
ssot_refs: []
---

# Format Compliance Governance

---

## Summary

- Added format compliance reporting and pre-commit enforcement.
- Added CI artifacts for compliance reports.
- Introduced scaffold for TOML/YAML/JSON templates under policy guardrails.
- Set monthly + pre-release compliance audit cadence and local pre-commit expectation.
- Added compliance diff reporting and auto-synced JSON allowlist docs.
- Added tracked TOML template example and quick reference commands.
- Integrated allowlist sync into policy and autonomous evolve workflows.
- Documented complexity lint allowance for resource registry generation helpers.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_compliance_report.py](../../../../scripts/run/run_compliance_report.py)
- `scripts/_shared/_evidence.py`
- [scripts/maintenance/diff_compliance_report.py](../../../../scripts/maintenance/diff_compliance_report.py)
- [scripts/maintenance/scaffold_format_templates.py](../../../../scripts/maintenance/scaffold_format_templates.py)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/generate/generate_resource_registry.py](../../../../scripts/generate/generate_resource_registry.py)
- [scripts/sync/sync_format_selection_guide.py](../../../../scripts/sync/sync_format_selection_guide.py)
- `docs/ssot/guides/reference/format-selection-guide.md`
- `docs/ssot/guides/reference/quick-reference.md`
- [docs/studies/format_templates/config.example.toml](../../../../docs/studies/format_templates/config.example.toml)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)

---

## Spec Delta

- Format compliance reports are now a required output in policy and pre-commit.
- Format template scaffolding is standardized for repo configs.
- Compliance audits run monthly and pre-release; local pre-commit install is required.
- Compliance diff reports highlight newly introduced violations.
- JSON allowlist documentation is auto-synced from policy sources.

---

## Risks

- Pre-commit hooks add time to commits; mitigate via changed-only policy gates and check-only
  compliance runs.

---

## Validation

- `python -m scripts.run.run_policy --changed-only --log-json`
- `python -m scripts.run.run_changed_tests --evidence-tag format-audit-20260226-tests`
- `python -m scripts.sync.sync_format_selection_guide`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
