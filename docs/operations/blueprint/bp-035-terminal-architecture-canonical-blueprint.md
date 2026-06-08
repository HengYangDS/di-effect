---
Status: active
Date: 2026-06-08
---

# Terminal Architecture Canonical Blueprint

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Blueprint Index](README.md)
- **Expanded design**:
  [BP-034 Dual-Rail Perfect Terminal
  Architecture](bp-034-dual-rail-perfect-terminal-architecture.md)

## Purpose

This blueprint is the compact authority contract for the repository terminal state. It absorbs the
design-prep terminal material through BP-034, names the non-negotiable architecture laws, and turns
the larger design into a staged closeout contract.

Use this document as the first read before starting broad architecture, framework, package topology,
runtime substrate, data platform, native hot-path, or agentic-surface work. Use BP-034 when the
expanded rationale, family absorption matrix, IR taxonomy, and landing detail are needed.

The north-star ruling is:

```text
di-effect is a Tao Kernel Compiler implemented in repo-native DI-Effect style.
```

---

## Claim Boundary

The terminal blueprint separates fact from target design.

| Claim class            | Authority source                                               | Permitted wording                             |
| ---------------------- | -------------------------------------------------------------- | --------------------------------------------- |
| current implementation | `dev` code, specs, checks, and generated evidence              | current support                               |
| active program         | live OpenSpec changes, active blueprints, and task worktrees   | planned slice or active migration             |
| target architecture    | this blueprint and BP-034                                      | target, selected role, or admission rule      |
| quarry evidence        | absorbed design-prep ledgers, retired worktrees, and PoC packs | evidence input only                           |
| inference              | architecture judgment derived from the above                   | explicit judgment, not an implementation fact |

Design-prep is no longer an implementation source. Any remaining design-prep idea enters current
authority only through a named OpenSpec change, code or doc update, proof evidence, and local
closeout. Bulk merge, branch resurrection, and prose-only promotion are outside the terminal
contract.

---

## Terminal Grammar

All terminal work lowers through one grammar:

```text
declaration
  -> normalized artifact or typed contract
  -> typed IR
  -> EffectProgram
  -> injected handler environment
  -> Result
  -> EventBus
  -> EvidenceBundle
  -> ChronicleFact
```

The public operating surface compresses this into:

```text
Declare -> Compile -> Run -> Prove -> Evolve
```

Imperative code is permitted at parser shells, provider SDK edges, migrations, and profiled native
hot paths. It is not permitted to become a parallel semantic center.

---

## Non-Negotiable Laws

1. `di-effect-core` owns the substrate grammar: `Result`, `Effect`, `Computation`, injector,
   `Clock`, and `EventBus`.
1. Governance, data, ML, backtest, trading, tooling, CLI, MCP, and adapter code must converge on the
   same declaration-to-effect-to-evidence style when touched for terminal work.
1. External frameworks enter by role only: provider, effect handler, compiler target, projection
   shell, proof tool, or front end.
1. A framework cannot be promoted without a role membrane, deletion target, proof evidence,
   performance or DX note where relevant, rollback path, and warm alternate or cold exit.
1. IR is the repo-owned portable semantic ABI across both rails, not only a query abstraction.
1. Carriers, engines, registries, catalogs, schedulers, portals, and hosted agent memory never own
   semantic authority.
1. Package topology is derived from the grammar. Moving files without deleting a parallel dialect is
   not convergence.
1. Agent-facing surfaces must be generated from bounded artifacts: subject cards, intent frames,
   role plans, transition capsules, workcells, handoff packets, and semantic graph projections.
1. Hot-path optimization must stay behind `NativeHotPathIR` and measured publication contracts. Rust
   is a first-class provider rail for proven hot paths, not a replacement semantic core.
1. Current-support claims must stay narrower than target-design claims until implementation and
   proof exist.

---

## Dual-Rail Target

The repository has two rails and one kernel.

| Rail               | Owns                                                                                    | Terminal proof obligation                                      |
| ------------------ | --------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| Rail A: System     | governance, OpenSpec, worktrees, command plane, proof, agents, Chronicle, delivery      | changes are governed, proven, compact, recoverable, and logged |
| Rail B: Capability | data, quant, ML, DL, research, backtest, trading, services, hot path, batch, and stream | capability is correct, reproducible, performant, and governed  |

Rail A proves Rail B. Rail B gives Rail A real product pressure. Neither rail is optional.

---

## Framework Role Membrane

The target framework set is not a shopping list. Each candidate has a bounded role.

| Area                   | Target posture                                                                               |
| ---------------------- | -------------------------------------------------------------------------------------------- |
| build and proof graph  | Pants as proof graph mechanism after pilot and deletion test                                 |
| local/cloud delivery   | Dagger as delivery program runner; hosted CI remains a thin launcher                         |
| durable transitions    | Direct DI-Effect for short transitions; Temporal only as a durable handler                   |
| config and policy      | typed repo contracts plus bounded CUE or JSON Schema projection; CEL for small predicates    |
| Python runtime         | Python 3.12+ only; uv and pixi as environment lanes where proven                             |
| CLI                    | canonical command runtime; parser frameworks stay parser shells                              |
| data ingestion and CDC | SeaTunnel and bounded CDC engines as data movement mechanisms                                |
| quant warehouse        | DolphinDB target; portable contracts own dataset semantics                                   |
| local analytics        | Polars, DuckDB, DataFusion, Ibis, SQLGlot, and Substrait below QueryIR or execution proof    |
| columnar and array ABI | Arrow, Parquet, Zarr, Icechunk, safetensors, and mmap-like carriers below publication IR     |
| metadata and lineage   | OpenMetadata, OpenLineage, OTel as projections or evidence transports                        |
| data quality           | repo-owned `QualityCheckIR`; Great Expectations, Soda, Pandera only as optional probes       |
| ML and feature serving | repo-owned contracts first; MLflow, Feast, serving stacks, and registries remain projections |
| native hot path        | Rust, PyO3, maturin, arrow-rs, and mmap/shared-memory crates behind `NativeHotPathIR`        |
| agent bridge           | MCP and generated capsules over repo authority; agent frameworks stay below `RolePlanIR`     |

Any framework not fitting this table must first prove the missing role membrane. A tool that wants
to own semantic identity, dependency authority, policy truth, workflow truth, or Chronicle memory is
a rival center and must be rejected or demoted.

---

## Capability And Data Platform Target

The repository target supports quant data, lakehouse-style publication, hybrid cloud, ML, DL,
backtest, trading, batch, and stream by contracts first:

```text
DataSourceContract
  -> DatasetContract
  -> FeatureContract
  -> LabelContract
  -> TrainingContract
  -> ModelContract
  -> BacktestContract
  -> SignalContract
  -> PortfolioContract or RiskContract
  -> ServiceBoundary
  -> Evidence
  -> Chronicle
```

The target data posture is warehouse-first and carrier-portable:

1. DolphinDB is the target hot quant warehouse after adapter proof.
1. Arrow is the in-memory ABI.
1. Parquet is the durable tabular archive and exit path.
1. Iceberg is activated only when multi-engine lakehouse table semantics are proven necessary.
1. Zarr v3 and Icechunk serve governed N-dimensional arrays and object-store evolution.
1. Same-host mutable dense alpha consumption remains a hot publication problem, not a Zarr-only
   problem.

The upper replacement for ad hoc `numpy.memmap` is a governed publication protocol:

```text
NativeHotPathIR
  -> HotMatrixPublication
  -> epoch manifest
  -> carrier-specific payload
  -> fence or atomic swap protocol
  -> EvidenceBundle
  -> ChronicleFact
```

This permits raw mmap, `.npy` `open_memmap`, Rust shared memory, Arrow IPC mmap, safetensors, Zarr,
or Icechunk by boundary. It rejects the false binary that Zarr must either replace every memmap use
or be irrelevant.

---

## Package Topology Target

The terminal package map is semantic, not historical.

| Role package           | Owns                                                            | Must not own                                     |
| ---------------------- | --------------------------------------------------------------- | ------------------------------------------------ |
| `di-effect-core`       | result/effect/computation substrate, injector, clock, event bus | repo governance, provider clients, command flows |
| `di-effect-contracts`  | provider-neutral contracts, IR schemas, artifact envelopes      | runtime execution or provider calls              |
| `di-effect-governance` | subject, transition, evidence, Chronicle, policy meaning        | generic automation mechanics                     |
| `di-effect-surface`    | CLI, MCP, API, and human or agent invocation shapes             | semantic decisions or provider payloads          |
| `di-effect-adapters`   | provider payload translation and SDK handlers                   | subject meaning or contract authority            |
| `di-effect-tooling`    | automation, generation, packaging, docs operations, checks      | governance or capability semantics               |
| capability packages    | domain subjects, contracts, IR builders, and proof seeds        | generic runtime substrate or vendor ownership    |

Each topology migration must name the subject owner, contract or IR owner, effect boundary, event
and clock binding, evidence path, Chronicle path, and local mechanism deletion target.

---

## Phase Gates

| Gate | Slice                                     | Closeout proof                                               |
| ---- | ----------------------------------------- | ------------------------------------------------------------ |
| 0    | canonical blueprint                       | OpenSpec, docs checks, current-vs-target wording             |
| 1    | IR and subject taxonomy                   | spec deltas, subject-card fixture, both-rail examples        |
| 2    | artifact envelope and source maps         | stable hash fixtures, source-map tests, projection deletion  |
| 3    | DI-Effect style gate                      | first Rail A and Rail B migrations with event/clock proof    |
| 4    | framework membrane registry               | machine-readable membranes, deletion tests, exit paths       |
| 5    | build/proof/delivery modernization        | Pants/Dagger pilots and parity evidence                      |
| 6    | native hot-path and carrier proof         | multi-reader benchmark, consistency proof, carrier drill     |
| 7    | data and quant golden path                | ingest/PIT/freshness/quality/evidence replay                 |
| 8    | ML, DL, backtest, trading, serving        | reproducibility, model/backtest/risk/service contract proof  |
| 9    | durable transitions and Chronicle closure | replay, compensation, fact validation, evolution intent      |
| 10   | hybrid cloud and lakehouse bridge         | cold-carrier replay, metadata and lineage rebuild            |
| 11   | compression and deletion                  | mechanism reduction, duplicate concept reduction, cold start |

Each gate lands through small OpenSpec changes and task worktrees. A downstream gate may pilot a
narrow mechanism early only when it does not bypass an earlier semantic owner.

---

## Current Non-Claims

This blueprint does not claim that current `dev` already has:

1. complete Pants or Dagger ownership of build, proof, or delivery;
1. active SeaTunnel, DolphinDB, Temporal, OpenMetadata, OpenLineage, or MLflow production support;
1. a full lakehouse table plane or hybrid-cloud runtime;
1. full Rust/PyO3 native hot-path publication;
1. complete package topology convergence; or
1. whole-repo DI-Effect style conformance.

Those are target routes. They become current support only after code, specs, tests, evidence, and
closeout make them true.
