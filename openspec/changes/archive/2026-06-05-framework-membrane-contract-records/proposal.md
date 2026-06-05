# Proposal: framework-membrane-contract-records

---

## Why

The terminal architecture now records selected frameworks through role membranes, but the concrete
record shape still lives inside the tooling terminal-contract module family. That keeps framework
admission facts too local for reuse by proof packs, provider-boundary checks, agent packets, and
target-topology migrations.

This change promotes framework role membranes into a versioned shared contract while keeping all
frameworks in target-design posture. The result is a reusable admission record, not framework
activation.

---

## What Changes

In scope:

- Add a shared `FrameworkRoleMembrane` contract under `di-effect-contracts`.
- Add pure validation helpers for required fields, support status, role kind, deletion tests, and
  promotion evidence.
- Update the terminal architecture contract to consume the shared framework membrane contract
  directly.
- Add focused tests for the shared contract and terminal contract integration.
- Extend `provider-boundaries` so framework membrane records are versioned, shared contracts rather
  than local terminal-only record shapes.

Out of scope:

- Do not activate Pants, Dagger, Rust/PyO3, Arrow, Parquet, Zarr, Icechunk, SeaTunnel, DolphinDB, or
  any other framework.
- Do not migrate the data-platform target topology role membranes in this change.
- Do not add a framework registry, generated schema catalog, provider adapter, CLI command, or
  dependency group.
- Do not keep compatibility aliases for removed terminal-local framework membrane records.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-boundaries`: subject=framework-role-membrane-contract-records; reuse=extend;
  change=framework role membranes must use a shared versioned contract record with validation for
  role kind, support status, forbidden ownership, deletion tests, owner refs, token/performance
  notes, and current-support promotion evidence; facet:surface=schema; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `packages/di-effect-contracts/src/di_effect_contracts/repo/providers/frameworks.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_records.py`
  - `tests/unit/di_effect_contracts/test_framework_membranes.py`
  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`

- Interfaces, migrations, or operational risks:

  - Terminal role membrane payloads gain an explicit schema version field.
  - Existing terminal contract behavior remains target-contract-only and provider-neutral.
