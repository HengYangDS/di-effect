---
id: CHG-20260311-work-tracking-governance-lint-alignment
status: in_review
owner: architecture-committee
date: 2026-03-11
summary: Align work-tracking policy/provider modules and governance checks with current lint and layout gates.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/guides/reference/runbook-registry.md
  - docs/ssot/guides/reference/repo-layout.md
---

# Work-Tracking Governance Lint Alignment

---

## Summary

Normalize work-tracking governance modules so policy, lint, and module-layout gates pass
consistently in unattended rollout runs.

---

## Why

`run_autonomy_full_rollout --profile fast` advanced past earlier blockers and exposed hard failures
in `run_policy`:

- `ruff` violations in work-tracking policy/provider surfaces.
- module-layout violations in work-tracking module sections.
- missing spec-delta coverage for governance code edits.

This change records and scopes the remediation.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/provider.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/provider.py)
- [$label](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/__init__.py)
- [scripts/maintenance/run_autonomy_full_rollout.py](../../../../scripts/maintenance/run_autonomy_full_rollout.py)
- [scripts/checks/check_legacy_selector_residue.py](../../../../scripts/checks/check_legacy_selector_residue.py)

---

## Spec Delta

- Keep work-tracking provider enforcement behavior unchanged while making exception text
  lint-compliant.

- Keep provider API surface in `provider.py` and avoid forwarding exports in package `__init__`.
- Ensure module section headers follow the enforced layout schema.
- Ensure CI parity lane inside full autonomy rollout executes in Docker `gate-ci` service.

---

## Risks

- Low: import-path convenience from `di_effect_tooling.work_tracking` remains intentionally empty
  (`__all__ = []`); callers must import from `provider.py`.

- Low: message-string refactors could alter exact error text formatting.

---

## Validation

- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py packages/di-effect-tooling/src/di_effect_tooling/work_tracking/__init__.py packages/di-effect-tooling/src/di_effect_tooling/work_tracking/provider.py scripts/checks/check_legacy_selector_residue.py`
- `python -m scripts.checks.check_module_layout --changed-only`
- `pytest -q --no-cov tests/unit/di_effect_tooling/test_work_tracking_policy.py tests/unit/scripts/test_check_work_tracking_provider_contract.py tests/unit/scripts/test_check_legacy_selector_residue.py`
- `python -m scripts.run.run_policy`

---

## Rollback

- Revert this change file and associated code edits in one commit.

---

## Migration Notes

- No compatibility shim added.
- No behavior migration required for runtime configuration.

---

## Evidence

- [var/artifacts/autonomy/autonomy_full_rollout_report.json](../../../../var/artifacts/autonomy/autonomy_full_rollout_report.json)
- [var/reports/governance/governance-scorecard.json](../../../../var/reports/governance/governance-scorecard.json)
