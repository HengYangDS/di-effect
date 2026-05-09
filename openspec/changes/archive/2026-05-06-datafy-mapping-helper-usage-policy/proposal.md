# Proposal: datafy-mapping-helper-usage-policy

---

## Why

```text
packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
```

carries a large hard-coded rule inventory: scan roots, allowlists, generic-helper exceptions, TOML
write markers, canonical writer helper names, and the operator hint text all live inside the proof
script.

That shape makes inventory-only governance changes expensive and noisy because the repository must
edit AST enforcement code and rule data together. It also keeps one proof lane trapped in a Python
constant block instead of a tracked repo policy surface.

This change separates authority from execution: the proof entrypoint stays the same, but the rule
inventory moves into tracked policy plus a typed loader.

---

## What Changes

In scope:

- Add `.config/tooling/repo/mapping_helper_usage.toml` as the tracked rule inventory for
  mapping-helper proof.
- Add `di_effect_tooling.repo.mapping_helper_usage_policy` to load and validate that policy.
- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to consume policy-backed scan roots, allowlists, generic-helper rules, TOML markers, and helper
  hint text.

- Register the new policy surface in config-layout governance and update targeted tests.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Replacing `check_mapping_helper_usage` with a different proof entrypoint.
- Introducing CEL, CUE, OPA, or a generic rule-engine layer for this slice.
- Folding unrelated proof gates or the separate `support.py` workstream into this change.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=mapping-helper-proof-rules; reuse=extend; change=the
  mapping-helper proof lane derives governed rule inventory from tracked repo policy through a typed
  loader while preserving the existing CLI proof entrypoint; facet:lifecycle=validation;
  facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/mapping_helper_usage.toml`
  - `.config/tooling/repo/config_layout.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/mapping_helper_usage_policy.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/config/layout_policy.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

  - `tests/unit/di_effect_tooling/test_text_boundary_usage_policy.py`
  - `tests/unit/di_effect_tooling/repo/config/test_layout_policy.py`
  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/config/test_layout.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_text_boundary_usage_collection_rules.py
    ```

  - Path:

    ```text
    openspec/changes/datafy-mapping-helper-usage-policy/specs/proof-lane-execution/spec.md
    ```

- Interfaces, migrations, or operational risks:

  - `DI_EFFECT_MAPPING_HELPER_USAGE_POLICY_PATH` becomes the explicit override surface for local
    policy experiments and must stay shape-compatible with the tracked policy.
  - Inventory-only rule changes now land in TOML instead of ad hoc edits to the proof script.
