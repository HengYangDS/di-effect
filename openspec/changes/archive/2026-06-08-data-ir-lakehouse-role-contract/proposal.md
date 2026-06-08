# Proposal: Data IR Lakehouse Role Contract

## Why

BP-038 already classifies quant data, lakehouse, ML/DL, backtest, trading, batch, stream, and
hot-path
targets by repo-owned semantics first and mature framework mechanisms second. The weak point is that
the role map is still too prose-shaped for agents and future proof gates.

The repository needs one compact contract layer that records Ibis, SQLGlot, Substrait, DuckDB,
DataFusion, Polars, Arrow, PyArrow, Parquet, Iceberg, Delta, Zarr, Icechunk, Lance, memmap,
safetensors, Rust, ML, DL, and trading mechanisms as bounded roles rather than semantic owners.

## What Changes

- Add shared `DataPlatformRoleRecord` contracts under `di-effect-contracts`.
- Add a terminal data-platform role matrix under terminal architecture tooling.
- Project the role matrix through `TerminalArchitectureContract` and the terminal agent capsule.
- Add focused tests proving modern query, carrier, lakehouse, tensor, hot-path, ML/DL, backtest, and
  trading mechanisms stay below repo-owned contracts, IR, evidence, and Chronicle authority.

## Non-Goals

- No activation of SeaTunnel, DolphinDB, Iceberg, Delta, Lance, Ibis, DataFusion, Rust, ML
  registries,
  backtest engines, broker adapters, or cloud runtime support.
- No new optional dependency or requirements change.
- No execution of external engines or provider SDKs.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=data-ir-lakehouse-role-contract; reuse=extend; change=the data-platform
  role matrix becomes machine-readable contract evidence for query IR, carrier publication,
  lakehouse table semantics, array/tensor stores, hot-path carriers, ML/DL, backtest, and trading
  mechanisms; facet:surface=schema; facet:lifecycle=validation; facet:authority=repo-local

## Impact

- `packages/di-effect-contracts/src/di_effect_contracts/repo/data/`
- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/data_platform/roles.py
  ```

- `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py`
- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/agent_capsule.py
  ```

- `tests/unit/di_effect_contracts/test_data_platform_roles.py`
- `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`
- `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_capsule.py`
- `openspec/specs/data-platform/spec.md`
