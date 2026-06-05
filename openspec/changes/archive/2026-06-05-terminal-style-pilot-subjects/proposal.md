# Proposal: Terminal Style Pilot Subjects

---

## Why

BP-034 now has terminal IR taxonomy records, role membrane records, style audit records, and native
hot-path proof packs. The missing bridge is the first concrete Rail A subject and first concrete
Rail B subject that show how implementation work should be sliced through the DI-Effect style flow.

Without machine-readable pilot subjects, agents can keep treating the style audit as broad prose and
restart local design debates. This change records two target pilot subjects before any broad source
migration: one system proof subject and one capability runtime-plan subject.

---

## What Changes

In scope:

- Add a shared implementation-style pilot row contract and validation.
- Add terminal pilot rows for changed-scope proof and pipeline runtime-plan subjects.
- Project those rows from the terminal architecture contract.
- Add focused tests for row validation and terminal coverage.

Out of scope:

- No broad implementation rewrite.
- No migration claim for the selected subjects.
- No provider runtime activation.
- No new dependencies.
- No Pants, Dagger, Temporal, SeaTunnel, DolphinDB, OpenLineage, or OpenMetadata execution.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `ir-governance`: subject=terminal-style-pilot-subjects; reuse=extend; change=record the first Rail
  A and Rail B DI-Effect implementation style pilot subjects as target proof records;
  facet:lifecycle=authoring,validation; facet:surface=schema; facet:authority=repo-local;
  facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/style/pilots.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/style_pilots.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_contracts/test_implementation_style_pilots.py
    tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py
    ```

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains a `style_pilots` section.
  - The new rows are target pilot facts only and do not execute providers or certify migration.
