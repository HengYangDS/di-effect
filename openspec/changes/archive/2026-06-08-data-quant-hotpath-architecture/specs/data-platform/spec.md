# Delta for data-platform

---

## ADDED Requirements

### Requirement: Capability Target Support Uses Contract And Hot Publication Boundaries

Data-platform target support MUST lower quant data, lakehouse-style publication, hybrid cloud, ML,
DL, backtest, trading, batch production, stream production, and native hot paths through repo-owned
contracts, IR, effect programs, event emission, evidence, and Chronicle boundaries before any
external engine, carrier, registry, scheduler, broker, or cloud runtime is treated as selected
support.

#### Scenario: target scenario support stays contract-first

- GIVEN a capability plan names quant data, lakehouse, hybrid cloud, ML, DL, backtest, trading,
  batch, stream, or native hot-path support
- WHEN docs, specs, command output, or implementation plans describe that support
- THEN the claim MUST name the repo-owned contract or IR owner before naming SeaTunnel, DolphinDB,
  Arrow, Parquet, Iceberg, Zarr, Icechunk, Ibis, DataFusion, Polars, DuckDB, MLflow, Feast, broker
  gateways, or Rust handlers
- AND target-design mechanisms MUST remain non-current until a governed implementation slice lands
  code, proof, evidence, rollback, and local closeout

#### Scenario: query frameworks remain one IR band

- GIVEN a relational data slice evaluates Ibis, SQLGlot, Substrait, DuckDB, DataFusion, Polars, or
  DolphinDB SQL or scripts
- WHEN the slice defines repository IR authority
- THEN those tools MUST remain under `QueryIR` or `ExecutionIR` as authoring front ends, exchange
  artifacts, execution handlers, or parity proof tools
- AND they MUST NOT own dataset identity, PIT semantics, feature identity, policy truth, evidence
  judgment, native hot-path publication, or Chronicle facts

#### Scenario: hot matrix publication replaces naked memmap

- GIVEN same-host dense alpha, feature, or simulation matrices are refreshed for many local readers
- WHEN memmap, `.npy open_memmap`, Rust mmap or shared memory, safetensors, Arrow IPC mmap, Zarr,
  Icechunk, or Parquet/Iceberg carriers are selected
- THEN the selection MUST be represented as `NativeHotPathIR` plus `HotMatrixPublication`
- AND the publication MUST include subject id, contract hash, shape, dtype, order, dimensions, epoch
  id, freshness policy, writer id, atomic publish or fence strategy, reader compatibility, proof
  command, benchmark command, fallback carrier, cold exit substrate, evidence refs, and a
  Chronicle-ready fact boundary
- AND raw memmap or `.npy open_memmap` MAY remain the first hot carrier only as governed same-host
  dense ndarray projection rather than semantic truth
- AND Zarr MUST remain a durable governed chunked N-D artifact mechanism rather than a strict
  `numpy.memmap` replacement

#### Scenario: carrier roles stay boundary-specific

- GIVEN a capability slice publishes data or tensors for local research, hot alpha consumption,
  ML/DL training, backtest replay, service handoff, or hybrid-cloud exit
- WHEN maintainers select a carrier
- THEN Arrow IPC mmap or Feather MUST be used only as tabular columnar handoff or proof carrier
- AND Parquet MUST remain durable tabular archive and cold exit
- AND Iceberg MUST require a separate activation gate for multi-engine lakehouse table semantics
- AND safetensors MUST remain immutable tensor snapshot or bundle carrier
- AND Zarr v3 and Icechunk MUST remain governed chunked array, tensor, or object-store evolution
  carriers
- AND no carrier metadata alone may own PIT, quality, feature, model, backtest, risk, or promotion
  semantics

#### Scenario: rust hot path is a provider rail

- GIVEN profiling identifies a Python data, matrix, backtest, risk, or service hot path
- WHEN Rust, PyO3, maturin, arrow-rs, DataFusion, mmap crates, shared-memory crates, or native
  kernels are proposed
- THEN the implementation MUST sit behind `NativeHotPathIR` or a named execution handler membrane
- AND it MUST prove parity, performance value, Python boundary behavior, build or wheel closure,
  fallback behavior, and rollback before current support is claimed
- AND Rust MUST NOT replace `di-effect-core` semantics, contracts, effect programs, evidence, or
  Chronicle ownership

#### Scenario: PoC evidence does not activate production support

- GIVEN local PoC summaries, extraction corpus extraction corpus material, or external-package
  observations are used to justify a data-platform target role
- WHEN a change promotes or references that evidence
- THEN it MUST state the workload shape, current environment availability, measured or observed
  boundary, unsupported claims, and deletion target
- AND the evidence MUST remain relative role evidence until a governed adapter or runtime slice
  lands implementation proof, rollback proof, and local closeout
