---
Status: active
Date: 2026-06-08
---

# Data Quant Hot-Path Architecture

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Blueprint Index](README.md)
- **Terminal authority**:
  [BP-035 Terminal Architecture Canonical
  Blueprint](bp-035-terminal-architecture-canonical-blueprint.md)
- **Expanded authority**:
  [BP-034 Dual-Rail Perfect Terminal
  Architecture](bp-034-dual-rail-perfect-terminal-architecture.md)

## Purpose

This blueprint fixes the capability-rail target boundary for quant data, lakehouse-style
publication, hybrid cloud, ML, DL, backtest, trading, batch production, stream production, and
native hot paths.

It is not a new platform implementation claim. It is the activation contract for downstream governed
slices.

The ruling is:

```text
Capability meaning is repo-owned.
Mature frameworks own mechanisms.
Hot carriers are selected by publication boundary, not by universal preference.
```

---

## Claim Boundary

| Claim class                | Meaning                                                              | Allowed wording                   |
| -------------------------- | -------------------------------------------------------------------- | --------------------------------- |
| current implementation     | tracked `dev` code, specs, examples, checks, and generated evidence  | current support                   |
| target design              | BP-034, BP-035, this blueprint, and data-platform target specs       | target or selected role           |
| PoC evidence               | bounded local results under `/tmp/di-effect-framework-poc/results/*` | relative evidence, not SLA        |
| external extraction corpus | local `alphasim-dmgr` inspection and bounded proof packs             | scenario evidence only            |
| inference                  | architecture judgment derived from the above                         | explicit judgment or proof target |

Current `dev` does not activate SeaTunnel, DolphinDB production execution, Iceberg lakehouse tables,
Rust shared-memory publication, Zarr/Icechunk production tensor stores, Ibis/DataFusion runtime
support, model registries, broker trading, or cloud deployment as current support. Those are target
roles until promoted by a governed OpenSpec slice with code, proof, evidence, rollback, and local
closeout.

---

## Capability Chain

All capability work lowers through one chain:

```text
DataSourceContract
  -> DatasetContract
  -> FeatureContract
  -> LabelContract
  -> TrainingContract
  -> ModelContract
  -> BacktestContract
  -> SignalContract
  -> PortfolioRiskContract
  -> ServiceBoundary
  -> EffectProgram
  -> EventBus
  -> EvidenceBundle
  -> ChronicleFact
```

Engines, carriers, schedulers, model registries, trading gateways, catalogs, lineage portals, and
lakehouse table formats stay below the contract, IR, effect, evidence, and Chronicle boundary.

---

## Scenario Coverage

| Scenario                     | Repo-owned authority                                  | Mechanism roles                                                                |
| ---------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------ |
| batch ingest and CDC         | `DataSourceIR`, `DatasetIR`, PIT and freshness rules  | SeaTunnel primary target; Debezium compatibility ingress; local proof handlers |
| stream production            | ordering, watermark, checkpoint, idempotence          | SeaTunnel/Flink profile, broker bridges, freshness evidence                    |
| hot quant warehouse          | dataset, PIT, quality, feature, and serving contracts | DolphinDB target SoR after adapter proof; ClickHouse contingency only          |
| local query and analytics    | `QueryIR` and `ExecutionIR` subset                    | Ibis, SQLGlot, Substrait, DuckDB, DataFusion, Polars, DolphinDB scripts        |
| lakehouse and hybrid cloud   | artifact envelope, replay, lineage, retention         | Parquet exit; Iceberg only after multi-engine table semantics are required     |
| array and tensor publication | `CarrierPublicationIR`, tensor contracts              | Zarr v3, Icechunk, safetensors, object-store carriers                          |
| same-host dense alpha fanout | `NativeHotPathIR`, `HotMatrixPublication`             | raw mmap, `.npy open_memmap`, Rust mmap/shared memory, epoch manifests         |
| ML and DL lifecycle          | feature, label, training, model, promotion contracts  | MLflow, W&B, Feast, PyTorch, Ray, serving stacks as projections or handlers    |
| backtest and trading         | backtest, signal, portfolio, risk, service contracts  | vectorbt/backtrader-like engines, Rust/Python kernels, broker/OMS/EMS handlers |
| metadata, lineage, telemetry | evidence refs and Chronicle judgment                  | OpenMetadata, OpenLineage, OpenTelemetry, Prometheus/Grafana as projections    |

This table is MECE at the role level. A mechanism may appear in multiple scenarios only through a
different role membrane.

---

## Query IR Boundary

`QueryIR` is one IR band, not the whole repository IR.

The correct lowering is:

```text
DatasetContract or FeatureContract
  -> QueryIR
  -> ExecutionIR
  -> engine-specific plan, SQL, script, dataframe, or proof result
```

Ibis is a high-level relational authoring and backend-compilation candidate. SQLGlot is a
normalization and dialect tool. Substrait is a portable relational exchange artifact. DuckDB,
DataFusion, Polars, and DolphinDB are execution or parity handlers. None of them owns dataset
meaning, PIT semantics, feature identity, evidence judgment, or Chronicle memory.

The local PoC `query_artifact_ibis_sqlglot_duckdb_polars.v2` supports a narrow admission signal:
Ibis/SQLGlot can help cap repo hand-written query trees when parity and stable hashes are proven. It
does not prove production support for every expression, backend, or type.

---

## Carrier Selection

The hot-path question has no universal winner. The carrier is selected by publication boundary.

| Boundary                                   | Preferred target role                                                  | Rejected simplification                   |
| ------------------------------------------ | ---------------------------------------------------------------------- | ----------------------------------------- |
| same-host mutable dense ndarray fanout     | raw mmap, `.npy open_memmap`, or Rust mmap/shared memory with manifest | Zarr as strict `numpy.memmap` replacement |
| same-host read-only dense tensor snapshot  | safetensors when immutable bundle and inline metadata matter           | mutable ndarray authority                 |
| same-host tabular columnar handoff         | Arrow IPC mmap or Feather                                              | custom row payload protocol               |
| durable governed N-D array publication     | Zarr v3 with repo-owned tensor contract                                | deriving dataset truth from Zarr attrs    |
| versioned object-store array evolution     | Icechunk over Zarr after activation                                    | object store as semantic owner            |
| durable tabular archive and warehouse exit | Parquet; Iceberg after lakehouse table semantics are necessary         | lakehouse-first architecture              |

Zarr is a higher-level replacement for hand-rolled chunked tensor artifact stores. It is not a
strict superset of mmap for dense local page-cache sharing. The `alphasim-dmgr` inspection shows
real consumers still use direct `np.memmap(...)` and `np.load(..., mmap_mode="r")` for binary
comparison, correlation, and alpha-style matrix access; that pattern is a hot publication problem,
not a generic array-store problem.

The upper replacement for ad hoc memmap is therefore:

```text
NativeHotPathIR
  -> HotMatrixPublication
  -> epoch manifest
  -> carrier-specific payload
  -> atomic publish or fence protocol
  -> reader compatibility policy
  -> EvidenceBundle
  -> ChronicleFact
```

---

## HotMatrixPublication Contract

A governed hot matrix publication must include:

1. subject id and contract hash;
1. shape, dtype, order, dimensions, calendar version, symbol universe version, and feature version;
1. update cadence, freshness window, and stale-read policy;
1. writer id, epoch id, update mode, and atomic publish or sequence-lock strategy;
1. carrier id, carrier version, path layout, and sidecar or inline metadata policy;
1. reader count target, representative access pattern, and compatibility promise;
1. content hash, region hash, or chunk hash where feasible;
1. proof command, benchmark command, parity command, and torn-read or partial-refresh check;
1. fallback carrier, warm alternate, and cold exit substrate; and
1. evidence refs and Chronicle-ready transition fact.

For the specific single-machine intraday refresh case with one matrix and dozens of alpha factor
readers, a naked `numpy.memmap` file is not the target. The target is a governed publication record
whose first carrier may still be mmap or `.npy open_memmap` while the semantic authority moves to
the manifest, proof, evidence, and Chronicle boundary. Rust shared memory becomes an upgrade only
after it proves parity, fence safety, and material performance value.

---

## PoC Evidence Boundary

The retained local PoCs support these bounded observations:

1. `alphasim_intraday_mmap_zarr_poc_large` observed dense row-copy reads where raw memmap and
   `.npy open_memmap` were materially faster than row-chunked Zarr for the tested same-host shape.
1. `zarr_vs_numpy_memmap_semantics.v1` observed Zarr carrying chunk, resize, dimension, feature, and
   contract metadata that memmap requires sidecars to express.
1. `memmap_upper_replacement_candidates.v1` selected a role split: mmap/open_memmap for local
   mutable scratch, safetensors for immutable tensor bundles, Zarr for chunked tensor stores, and
   Arrow IPC mmap for tabular columnar consumers.
1. `arrow_pyarrow_interchange_abi.v1` supported Arrow as the cross-engine columnar ABI and Parquet
   bridge in the tested case.
1. `substrait_datafusion_sql_plan.v1` supported Substrait/DataFusion as a relational plan exchange
   candidate in the tested subset.

These are relative local proof signals. They are not current production SLAs, not framework
promotion, and not a license to store raw PoC artifacts in tracked source.

---

## Activation Gates

| Gate                         | Required proof                                                                  |
| ---------------------------- | ------------------------------------------------------------------------------- |
| QueryIR front end            | supported expression subset, stable semantic hash, backend parity, exit path    |
| DolphinDB target SoR         | adapter contract, PIT proof, replay, export to portable carriers, rollback      |
| SeaTunnel ingest             | source contract mapping, engine profile, CDC ordering, idempotence, replay      |
| Arrow/Parquet carrier        | schema metadata, hash, cross-engine parity, cold replay                         |
| Zarr/Icechunk tensor carrier | tensor contract, chunk policy, metadata policy, object-store/version proof      |
| mmap/open_memmap hot carrier | epoch manifest, atomic publish, multi-reader benchmark, torn-read negative test |
| Rust hot path                | `NativeHotPathIR`, parity, benchmark, Python boundary, wheel/build proof        |
| ML/DL lifecycle              | model contract, reproducibility, promotion transition, rollback evidence        |
| backtest/trading             | market snapshot, feature snapshot, costs/slippage/risk proof, adapter rollback  |
| hybrid cloud                 | container delivery, object-store replay, metadata/lineage rebuild, cold exit    |

No activation gate is satisfied by an optional dependency entry, a PoC file, a historical extraction
corpus row, or a framework's own metadata alone.
