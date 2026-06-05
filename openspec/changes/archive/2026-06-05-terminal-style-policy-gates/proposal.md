# Proposal: Terminal Style Policy Gates

---

## Why

BP-034 requires lint or policy checks that prevent new semantic logic inside parser shells and
provider adapters. The repository now has style examples, audits, and pilot rows, but the gate
definitions themselves are not yet machine-readable.

This change records the style gates as target policy facts and binds them to existing proof,
boundary, and fixture surfaces. It does not create a broad source scanner or claim that every
semantic leak is blocked as of 2026-06-06.

---

## What Changes

In scope:

- Add a shared implementation-style gate row contract and validation.
- Add terminal gates for CLI parser shells, provider membranes, and data pipeline runtime binding.
- Project those gates from the terminal architecture contract.
- Add focused tests for row validation and terminal coverage.

Out of scope:

- No broad source scanning.
- No provider runtime activation.
- No new dependencies.
- No claim that all semantic leaks are detected as of 2026-06-06.
- No CLI, adapter, or pipeline rewrite.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `ir-governance`: subject=terminal-style-policy-gates; reuse=extend; change=publish
  machine-readable DI-Effect implementation style policy gates for parser, adapter, and capability
  runtime boundaries; facet:lifecycle=authoring,validation; facet:surface=schema;
  facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/style/gates.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/style_gates.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_contracts/test_implementation_style_gates.py
    tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py
    ```

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains a `style_gates` section.
  - The new rows are target policy-gate facts only and do not execute providers or scan source code.
