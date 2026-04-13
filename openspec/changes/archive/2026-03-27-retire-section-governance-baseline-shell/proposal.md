# Proposal: Retire empty section-governance baseline shell

______________________________________________________________________

## Intent

Remove the tracked empty section-governance trend baseline once the repository no longer carries
any grandfathered section-governance regressions behind it.

______________________________________________________________________

## Scope

In scope:

- retire the tracked empty `resources/locks/section-governance.baseline.json` file;
- stop default policy and weekly-report flows from passing a baseline path solely to preserve that
  zero-entry shell; and
- refresh allowlists, generated docs, and tests so explicit custom baseline paths remain supported
  without a tracked default file.

Out of scope:

- changing section-governance rule semantics or waiver handling beyond default baseline removal;
- removing the tracked format-compliance diff baseline; and
- introducing any replacement tracked section-governance baseline file.

______________________________________________________________________

## Approach

Convert section-governance from "tracked zero baseline" mode to strict default operation. Delete the
empty baseline artifact, make the default baseline configuration optional, keep explicit custom
baseline paths supported for manual regression comparison, and refresh generated proof-governance
surfaces so they no longer advertise the retired file.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=retire tracked empty section-governance trend baseline so default
  policy/reporting flows stop requiring a zero-entry placeholder while explicit custom baseline
  paths remain supported

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `resources/locks/section-governance.baseline.json`
  - [.config/tooling/repo/section_governance.toml](../../../../.config/tooling/repo/section_governance.toml)
  - [.config/tooling/repo/governance_reporting.toml](../../../../.config/tooling/repo/governance_reporting.toml)
  - [.config/tooling/repo/format_selection.toml](../../../../.config/tooling/repo/format_selection.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py)
  - [scripts/checks/check_section_governance.py](../../../../scripts/checks/check_section_governance.py)
  - [scripts/maintenance/generate_governance_weekly_report.py](../../../../scripts/maintenance/generate_governance_weekly_report.py)
  - [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [scripts/sync/sync_format_selection_guide.py](../../../../scripts/sync/sync_format_selection_guide.py)
  - [docs/guides/reference/format-selection-guide.md](../../../../docs/guides/reference/format-selection-guide.md)
  - [docs/\_generated/quality_tooling_inventory.md](../../../../docs/_generated/quality_tooling_inventory.md)
  - [tests/unit/di_effect_cli/test_run_policy.py](../../../../tests/unit/di_effect_cli/test_run_policy.py)
  - [tests/unit/di_effect_tooling/test_format_selection.py](../../../../tests/unit/di_effect_tooling/test_format_selection.py)
  - [tests/unit/di_effect_tooling/test_governance_reporting_policy.py](../../../../tests/unit/di_effect_tooling/test_governance_reporting_policy.py)
  - [tests/unit/di_effect_tooling/test_section_governance_policy.py](../../../../tests/unit/di_effect_tooling/test_section_governance_policy.py)
  - [tests/unit/scripts/test_generate_governance_weekly_report.py](../../../../tests/unit/scripts/test_generate_governance_weekly_report.py)

- Interfaces, migrations, or operational risks:

  - Default section-governance flows will no longer advertise or pass a tracked baseline path when
    no grandfathered regressions exist.
  - Explicit custom baseline paths remain available for ad hoc regression comparisons and continue
    to fail fast when the caller points at a missing file.

______________________________________________________________________

## Affected Specs

- [openspec/specs/proof-baseline/spec.md](../../../specs/proof-baseline/spec.md)
