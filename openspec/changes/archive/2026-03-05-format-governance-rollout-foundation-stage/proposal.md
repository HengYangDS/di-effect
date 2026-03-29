---
id: CHG-20260305-format-governance-rollout-foundation-stage
status: accepted
owner: unassigned
date: 2026-03-05
summary: Implemented foundation-stage CI policy for format selection.
links:
  spec:
  decision:
ssot_refs: []
---

# Format Governance Rollout Foundation Stage

---

## Summary

- Implemented foundation-stage CI policy for format selection:

  - changed-file checks are blocking;
  - full-repo scan runs in warning-only mode.

- Added exception registry (`.config/tooling/repo/format_exceptions.toml`) with owner/reason/expiry.
- Added owner mapping registry (`.config/tooling/repo/owners.toml`) for migration audit bucketing.
- Extended migration audit to resolve owners from registry first (fallback: CODEOWNERS).
- Extended compliance report to include exception-registry health.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_format_selection.py](../../../../scripts/checks/check_format_selection.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/run_compliance_report.py](../../../../scripts/run/run_compliance_report.py)
- [scripts/maintenance/format_migration_audit.py](../../../../scripts/maintenance/format_migration_audit.py)
- [packages/di-effect-tooling/src/di_effect_tooling/format/checks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/format/checks.py)
- [packages/di-effect-tooling/src/di_effect_tooling/format/exceptions.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/format/exceptions.py)
- [.github/workflows/ci.yml](../../../../.github/workflows/ci.yml)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- `.config/tooling/repo/format_exceptions.toml`
- [.config/tooling/repo/owners.toml](../../../../.config/tooling/repo/owners.toml)

---

## Spec Delta

- Format exceptions now require explicit metadata (owner, reason, expiry).
- Migration backlogs are owner-addressable without relying on GitHub CODEOWNERS.
- CI policy now supports staged strictness via `DI_EFFECT_FORMAT_SELECTION_FULL_STRICT`.

---

## Risks

- Full warning mode may hide pre-migration violations if warning logs are ignored.
- Owner mappings require ongoing curation to remain aligned with team boundaries.

---

## Validation

- `python -m scripts.checks.check_format_selection --changed-only`
- `python -m scripts.checks.check_format_selection --warn-only`
- `python -m scripts.maintenance.format_migration_audit`
- `python -m scripts.run.run_compliance_report`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Foundation stage default: keep `DI_EFFECT_FORMAT_SELECTION_FULL_STRICT=0`.
- Strict stage cutover: set `DI_EFFECT_FORMAT_SELECTION_FULL_STRICT=1` once warnings are burned
  down.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
