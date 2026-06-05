# Proposal: IR Family Contract Records

---

## Why

The terminal architecture already publishes machine-readable IR-family rows, but the row type still
lives under the terminal tooling runtime. That keeps an IR taxonomy contract in a consumer package
instead of the shared contract layer that provider membranes, proof packs, and capability topology
records can reuse.

This change extracts the reusable record shape and validation rules into `di-effect-contracts` while
keeping the terminal architecture responsible for its selected default family set.

---

## What Changes

In scope:

- Add a shared versioned IR-family contract record with projection and validation helpers.
- Update terminal architecture helpers to consume the shared type.
- Add focused contract and terminal tests for schema projection and validation.

Out of scope:

- No new IR taxonomy entries.
- No Pants, Dagger, Rust, data-platform, or provider runtime activation.
- No migration of data-platform topology records.
- No dependency or build-system selection changes.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `ir-governance`: subject=shared-ir-family-contract-records; reuse=extract;
  change=extract reusable IR-family record and validation authority from terminal-local tooling into
  shared contracts

---

## Impact

- Affected code/tests:

  - `packages/di-effect-contracts/src/di_effect_contracts/repo/ir/families.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_records.py`
  - `tests/unit/di_effect_contracts/test_ir_families.py`
  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`

- Interfaces, migrations, or operational risks:

  - Existing terminal architecture payload shape remains stable except for the added shared
    `schema_version` field on each IR-family row.
  - The terminal tooling import path for `TerminalIRFamily` is retired rather than preserved as an
    alias shell.
