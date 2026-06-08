# Delta for data-platform

## ADDED Requirements

### Requirement: Data Platform Mechanism Roles Are Machine-Readable

Quant data, query, lakehouse, carrier, hot-path, ML/DL, backtest, and trading mechanism roles MUST
be represented as machine-readable records before they are used as selected target architecture
evidence. The records MUST keep repo-owned contracts, IR, evidence, and Chronicle facts above
framework mechanisms.

#### Scenario: modern data mechanisms remain bounded roles

- GIVEN terminal architecture names Ibis, SQLGlot, Substrait, DuckDB, DataFusion, Polars, Arrow,
  PyArrow, Parquet, Iceberg, Delta, Zarr, Icechunk, Lance, numpy memmap, safetensors, Rust, Feast,
  MLflow, W&B, PyTorch, Ray, vectorbt, backtrader, or broker adapters
- WHEN those mechanisms are projected into terminal architecture or an agent capsule
- THEN each mechanism MUST appear in a data-platform role record with semantic owner, support stage,
  IR refs, authority refs, allowed outputs, forbidden ownership, proof gates, rejected
  simplifications, fallback, warm alternate, cold exit, agent-budget note, and performance note
- AND no mechanism role MAY claim semantic-owner, truth-owner, or source-of-truth authority
- AND target, PoC, deferred, and resolver-lane rows MUST NOT imply current backend activation
