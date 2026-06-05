# Proposal: Terminal IR Taxonomy Records

---

## Why

The terminal architecture blueprint defines a full dual-rail IR taxonomy, but the machine-readable
terminal contract still exposes only the first subset. That leaves important capability-plane
concepts such as `QueryIR`, `TrainingIR`, `BacktestIR`, `PortfolioRiskIR`, and
`ServiceBoundaryIR` recoverable from prose instead of contract records.

This change makes the terminal taxonomy explicit in code so agents, proof packs, and framework
membranes can reason from bounded records instead of rereading BP-034 tables.

---

## What Changes

In scope:

- Expand terminal IR-family records to cover the full BP-034 system and capability taxonomy.
- Update required terminal IR-family ids and tests.
- Preserve `QueryIR` as a relational segment IR with Ibis, Substrait, SQLGlot, DuckDB, DataFusion,
  and DolphinDB SQL/script listed only as allowed backends for that band.

Out of scope:

- No provider runtime activation.
- No dependency additions for Ibis, Substrait, SQLGlot, DuckDB, DataFusion, DolphinDB, ML, DL,
  backtesting, serving, or risk engines.
- No Rust native build lane or hot-path implementation.
- No data-platform topology migration.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `ir-governance`: subject=terminal-ir-taxonomy-records; reuse=extend;
  change=extend terminal machine-readable IR-family records from first subset to full BP-034
  taxonomy

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_ir_taxonomy.py
    ```

  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains additional `ir_families` rows.
  - Existing IR-family rows retain their schema and field names.
  - Added backend names are target-design metadata only and do not make provider execution claims.
