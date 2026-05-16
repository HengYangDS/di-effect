# Proposal: strict-push-import-style-repair

---

## Why

Strict branch publication advanced to import-style validation and found changed test surfaces that
bound module namespaces through package projection imports. The strict push repair should align
those tests with the canonical direct module namespace import style.

---

## What Changes

In scope:

- Replace module namespace projection imports with direct full-module imports.
- Preserve existing aliases and test behavior.
- Keep symbol imports unchanged.

Out of scope:

- Changing test assertions or runtime behavior.
- Changing import-style policy.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-import-style; reuse=extend; change=Strict push proof
  repairs bind module namespaces through direct full-module imports; facet:surface=cli;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/autonomy/test_coordination_status.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_longrun.py`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_ledger.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_explain.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_templates.py`

- Interfaces, migrations, or operational risks:

  - No behavior change is intended; imports keep the same aliases.
