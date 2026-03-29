---
id: CHG-20260305-governance-runtime-rollout-hardening
status: accepted
owner: unassigned
date: 2026-03-05
summary: Pushed existing governance externalization commit to remote branch.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-05 Governance Runtime Rollout Hardening

---

## Summary

- Pushed existing governance externalization commit to remote branch.
- Landed governance-runtime follow-up automation for weekly governance reporting,
  section scaffolding, mapping generation, and governance scorecards.

- Added py36 changed-only fast gate support and rollout lane integration.

**From Scope:**

- New policy files:

  - [.config/tooling/repo/governance_reporting.toml](../../../../.config/tooling/repo/governance_reporting.toml)
  - [.config/tooling/repo/py36_compat.toml](../../../../.config/tooling/repo/py36_compat.toml)

- New policy loaders:

  - `di_effect_tooling.repo.governance_reporting_policy`
  - `di_effect_tooling.repo.py36_compat_policy`

- New scripts:

  - [scripts/maintenance/scaffold_section_headers.py](../../../../scripts/maintenance/scaffold_section_headers.py)
  - [scripts/maintenance/generate_governance_weekly_report.py](../../../../scripts/maintenance/generate_governance_weekly_report.py)
  - [scripts/generate/generate_governance_mapping.py](../../../../scripts/generate/generate_governance_mapping.py)
  - [scripts/maintenance/generate_governance_scorecard.py](../../../../scripts/maintenance/generate_governance_scorecard.py)

- Updated orchestration:

  - `justfile` governance rollout lanes and quality-gate recipes.
  - [scripts/maintenance/run_autonomy_full_rollout.py](../../../../scripts/maintenance/run_autonomy_full_rollout.py)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)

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

- `python -m pytest --no-cov -q tests/unit/scripts/test_check_py36_compat.py`
- `python -m pytest --no-cov -q tests/unit/scripts/test_scaffold_section_headers.py`
- `python -m pytest --no-cov -q tests/unit/scripts/test_generate_governance_mapping.py`
- `python -m pytest --no-cov -q tests/unit/scripts/test_generate_governance_weekly_report.py`
- `python -m pytest --no-cov -q tests/unit/scripts/test_generate_governance_scorecard.py`
- `python -m pytest --no-cov -q tests/unit/scripts/test_check_config_layout.py tests/unit/scripts/test_run_autonomy_full_rollout.py`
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
