# Proposal: Terminal Style Guide Examples

---

## Why

BP-034 requires style guide examples for the terminal implementation flow. The repository now has
style audits and first-subject pilot records, but agents still need compact reusable examples that
show where parser shells, provider adapters, and capability runtimes stop owning semantics.

This change turns the style examples into machine-readable contract rows. The rows make future
style-gate work more consistent without starting broad migration or activating provider frameworks.

---

## What Changes

In scope:

- Add a shared implementation-style example row contract and validation.
- Add terminal examples for CLI declaration shells, provider membranes, and data pipeline runtime
  plans.
- Project those examples from the terminal architecture contract.
- Add focused tests for example validation and terminal coverage.

Out of scope:

- No broad source scanning.
- No behavioral migration claim.
- No provider runtime activation.
- No new dependencies.
- No CLI, adapter, or pipeline rewrite.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `ir-governance`: subject=terminal-style-guide-examples; reuse=extend; change=publish
  machine-readable DI-Effect implementation style guide examples for parser, adapter, and
  capability surfaces; facet:lifecycle=authoring,validation; facet:surface=schema;
  facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/style/examples.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/style_examples.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_contracts/test_implementation_style_examples.py
    tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py
    ```

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains a `style_examples` section.
  - The new rows are style-guide facts only and do not execute providers or certify migration.
