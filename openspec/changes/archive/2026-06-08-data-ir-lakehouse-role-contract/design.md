# Design: Data IR Lakehouse Role Contract

## Decision

Represent data-platform mechanism selections as `DataPlatformRoleRecord` rows. A row records one
mechanism, scenario, semantic owner, support stage, IR refs, authority refs, allowed outputs,
forbidden ownership, proof gates, rejected simplifications, fallback path, warm alternate, cold
exit substrate, agent budget note, and performance note.

The reusable record lives in `di-effect-contracts`; the terminal role matrix lives in tooling
because
it is this repository's BP-038 target selection.

## Role Boundary

The contract keeps these facts separate:

- repo-owned semantics: contracts, IR, evidence, and Chronicle facts;
- framework mechanisms: authoring, normalization, exchange, execution, carrier, projection, or
  handler roles;
- support stage: target design, PoC evidence, deferred candidate, resolver lane, or current support;
- activation proof: separate governed slices, not optional dependency presence.

## Coverage

The terminal matrix covers:

- query front ends and exchange: Ibis, SQLGlot, Substrait, DuckDB, DataFusion, Polars;
- columnar and table carriers: Arrow, PyArrow, Parquet, Iceberg, Delta, Lance;
- arrays and hot paths: Zarr, Icechunk, numpy memmap/open memmap, safetensors, Rust;
- ML/DL: Feast, MLflow, W&B, PyTorch, Ray;
- backtest/trading: vectorbt, backtrader, broker adapter boundaries.

No row can claim semantic-owner, truth-owner, or source-of-truth mechanism roles. Current support
would require promotion evidence refs; the terminal matrix intentionally records target, PoC, or
deferred stages only.

## Agent Posture

The terminal agent capsule now includes compact data-platform role rows. Agents can answer “what is
the role of Ibis/Arrow/Zarr/Iceberg/etc.” from bounded rows rather than opening BP-038 plus multiple
terminal registries.
