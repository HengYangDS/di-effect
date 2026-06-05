# Proposal: Terminal Role Membrane Registry

---

## Why

Terminal architecture role membranes are machine-readable, but the selected terminal rows still live
inside the terminal contract helper and cover only the first subset. BP-034 names a wider framework
role map and Phase 4 deletion-test set, including Temporal, OpenMetadata, OpenLineage, Polars,
DuckDB, DataFusion, Icechunk, and query authoring tools.

This change moves the terminal membrane row set into a concrete registry module and expands the
target-design records so framework choices are bounded by shared membrane contracts instead of
being recovered from prose.

---

## What Changes

In scope:

- Extract terminal role membrane ids and records into a concrete runtime module.
- Expand terminal role membranes to cover BP-034 Phase 4 and QueryIR/EvidenceIR framework anchors.
- Add focused tests for registry completeness and target-design status.

Out of scope:

- No provider runtime activation.
- No dependency additions for Temporal, OpenMetadata, OpenLineage, OpenTelemetry, Polars, DuckDB,
  DataFusion, Ibis, SQLGlot, Substrait, Icechunk, or other target frameworks.
- No data-platform topology migration.
- No promotion to `current-lts` support.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `provider-boundaries`: subject=terminal-role-membrane-registry; reuse=extend;
  change=expand terminal selected framework membranes and move terminal row ownership out of the
  contract helper

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_role_membranes.py
    ```

  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains additional `role_membranes` rows.
  - Existing role membrane payload fields remain stable.
  - Added framework names are target-design metadata only and do not make provider execution claims.
