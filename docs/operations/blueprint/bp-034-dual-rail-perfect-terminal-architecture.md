---
Status: active
Date: 2026-06-04
---

# Dual-Rail Perfect Terminal Architecture And Full-Chain Landing Plan

- **Status**: Active
- **Last Updated**: 2026-06-04
- **Reference map**: [Blueprint Index](README.md)

## Purpose

This blueprint is the tracked design anchor for the terminal architecture requested after the
dual-rail and design-prep review.

It answers three questions:

1. what the perfect terminal state of this repository is;
1. what full chain lands that state without another rewrite spiral; and
1. how retained design-prep target material is absorbed without omission, bulk copy, or
   present-tense overclaim.

The ruling is:

```text
di-effect becomes a Tao Kernel Compiler implemented in a repo-native DI-Effect style.
```

The repository owns meaning. Frameworks own mature mechanisms. Evidence and Chronicle decide what
actually happened.

## Fact Boundary

This document separates four kinds of claims.

| Claim class           | Meaning                                                                       | Allowed use                                      |
| --------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------ |
| current dev authority | tracked `dev` docs, specs, code, and generated facts                          | may describe current support                     |
| design-prep target    | retired design-prep quarry material preserved through tracked ledgers/docs    | may guide target design and future slices        |
| PoC evidence          | bounded local experiments, including `/tmp/di-effect-framework-poc/results/*` | may guide admission gates, not production claims |
| inference             | architecture judgment derived from the above                                  | must be labeled as a plan or target              |

The design-prep branch/worktree has been retired from the current Git topology. Its surviving
material is a quarry only through tracked ledgers, archived OpenSpec evidence, and this blueprint.
It is not an implementation source and must not be bulk merged or recreated as one. Any further
absorption happens through a named subject, OpenSpec change or blueprint update, code and docs when
behavioral, proof, and closeout evidence.

Current dev already contains the semantic spine:

1. Tao, Subject, Transition, Chronicle in `system/tao.md`;
1. `Effect`, `Result`, `Computation`, injector, and map-backend support in `di-effect-core`;
1. `PipelineSpec` and deterministic graph projection in `di-effect-data`;
1. governance planning as DI+Effect in `di-effect-governance`; and
1. provider membrane rules in OpenSpec.

Current dev does not yet contain the full terminal runtime:

1. no full Pants or Dagger proof graph;
1. no active SeaTunnel, DolphinDB, OpenMetadata, OpenLineage, or Temporal execution plane;
1. no complete native hot-path rail;
1. no full IR taxonomy across system and capability rails; and
1. no whole-repo implementation style convergence over DI-Effect.

## Executive Ruling

The correct next artifact is this perfect design document first, because implementation without this
contract would continue the observed failure mode: strong local ideas, weak global convergence.

The terminal chain is:

```text
Intent
  -> Subject
  -> Contract
  -> Artifact or IR
  -> Transition
  -> EffectProgram
  -> Backend
  -> Evidence
  -> Chronicle
  -> Evolution
```

The public human and agent surface compresses that into:

```text
Declare -> Compile -> Run -> Prove -> Evolve
```

The implementation style for new terminal work is:

```text
declaration
  -> normalized artifact
  -> typed IR
  -> EffectProgram
  -> injected handler environment
  -> Result
  -> EvidenceBundle
  -> ChronicleFact
```

This is not a slogan. It is the style gate for future code.

## Terminal Laws

### Law 1: DI-Effect Is The Implementation Grammar

New terminal code should converge on:

| Layer               | Owner                             | Allowed shape                                                  |
| ------------------- | --------------------------------- | -------------------------------------------------------------- |
| declaration         | subject owner package or OpenSpec | typed contract, rule, profile, pack, service boundary          |
| normalization       | artifact or contract compiler     | source refs, digest, normalized hash, source map               |
| execution algebra   | `Result`, `Effect`, `Computation` | pure composition with explicit environment and failure channel |
| handler environment | provider membrane                 | injected backend clients, runners, stores, proof tools         |
| evidence            | proof and governance packages     | replayable refs, bounded payloads, source hashes               |
| Chronicle           | governance/control plane          | judged fact only                                               |

Imperative code remains valid only at handler edges, hot-path kernels, migrations, and direct SDK
calls where procedural code is clearer. The semantic center stays declarative and effectful.

### Law 2: Frameworks Are Admitted By Role, Not Fashion

Every external framework must enter as exactly one of these roles:

| Role             | Meaning                                                         |
| ---------------- | --------------------------------------------------------------- |
| provider         | injected client, catalog, engine, runner, session, or resource  |
| effect_handler   | concrete side-effect implementation behind an effect program    |
| compiler_target  | generated runtime payload emitted from repo-owned IR            |
| projection_shell | CLI, portal, dashboard, CI shell, SDK, MCP, or hosted UI        |
| proof_tool       | test, type, lint, benchmark, replay, parity, or provenance tool |
| front_end        | bounded authoring syntax that lowers into repo-owned artifacts  |

If a candidate wants to own `Result`, `Effect`, `Computation`, dependency resolution, subject
identity, policy authority, workflow authority, dataset meaning, model lifecycle, or Chronicle fact,
it is a rival semantic center and must be rejected or demoted.

### Law 3: No Wrapper Empire

The repo may write:

1. contracts, IR, artifact envelopes, lowerers, source maps, and proof kits;
1. thin membranes over mature frameworks; and
1. continuity, deletion, and degraded-mode drills.

The repo must not hand-roll generic replacements for:

1. build graph and changed-scope proof where Pants can own the mechanism;
1. local/CI/cloud pipeline execution where Dagger can own the mechanism;
1. durable workflow execution where Temporal can own the mechanism;
1. ingest and CDC where SeaTunnel or bounded CDC engines can own the mechanism;
1. metadata, lineage, and telemetry portals where OpenMetadata, OpenLineage, and OTel can own the
   mechanism;
1. dataframe, query, columnar, and array carriers where Polars, DuckDB, DataFusion, Arrow, Parquet,
   Zarr, Icechunk, and related standards can own the mechanism; or
1. agent sessions where RolePlan, capsules, MCP, and adapter-frontends are enough.

### Law 4: IR Is The Portable Semantic ABI

IR is not only query IR.

IR is the repo-owned portable ABI between meaning and mechanism across both rails. Query IR is one
special case. The terminal system needs system IR, capability IR, carrier IR, execution IR, evidence
IR, and native hot-path IR.

### Law 5: Dual Rails Share One Kernel

There are two subject rails and one kernel.

| Rail               | Owns                                                                                     | Must prove                                                                    |
| ------------------ | ---------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Rail A: System     | governance, worktrees, OpenSpec, command plane, proof, agents, Chronicle, build/delivery | that changes are governed, proven, compact, and recoverable                   |
| Rail B: Capability | data, quant, ML, DL, research, backtest, trading, services, hot path                     | that product/business capability is correct, fast, reproducible, and governed |

Rail A governs and proves Rail B. Rail B gives Rail A business pressure and real performance
constraints. Neither rail is optional.

### Law 6: The Whole Repository Uses The DI-Effect Grammar

The terminal architecture is not "DI-Effect in core, local styles everywhere else." The whole
repository must converge on one execution grammar:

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

This applies to system rail and capability rail code. CLI commands, MCP tools, policy checks, proof
runners, adapters, data pipelines, governance transitions, and service boundaries are allowed to
keep imperative code only at parser shells, provider SDK edges, hot-path kernels, and direct runtime
adapters. Their semantic center must still be a pure function, `Computation`, or `EffectProgram`
returning `Result`.

`EventBus` and `Clock` are required runtime services, not optional decoration. Raw local time, ad
hoc logs, provider event streams, and command output may be evidence inputs, but they are not
semantic authority and they are not Chronicle truth. They must pass through injected runtime
services and judged evidence before becoming Chronicle facts.

### Law 7: Package Topology Is A Derived Runtime Shell

Package layout is not the system model. It is a replaceable realization of the kernel grammar.

The target package interpretation is:

| Package role           | Owns                                                          | Must not own                                     |
| ---------------------- | ------------------------------------------------------------- | ------------------------------------------------ |
| `di-effect-core`       | `Result`, `Effect`, `Computation`, injector, policy substrate | repo governance, provider clients, command flows |
| `di-effect-contracts`  | provider-neutral contracts, IR schemas, artifact envelopes    | runtime execution or provider calls              |
| `di-effect-governance` | subject, transition, evidence, Chronicle, policy meaning      | generic automation mechanics                     |
| `di-effect-surface`    | CLI, MCP, API, and human or agent invocation shape            | semantic decisions or provider payloads          |
| `di-effect-adapters`   | provider payload translation and SDK handlers                 | subject meaning or contract authority            |
| `di-effect-tooling`    | automation, generation, packaging, docsops, checks            | governance semantics or capability semantics     |
| capability packages    | domain subjects, contracts, IR builders, proof seeds          | generic runtime substrate or vendor ownership    |

When a package is split, merged, narrowed, or deleted, the proof must name the subject owner,
contract or IR owner, effect boundary, event and clock binding, evidence path, Chronicle path, and
local mechanism deletion target. Moving files without deleting a parallel execution dialect is not
terminal convergence.

## Perfect Object Model

The terminal object model is intentionally small.

| Object             | Meaning                                                         | Current basis                               | Terminal obligation                                         |
| ------------------ | --------------------------------------------------------------- | ------------------------------------------- | ----------------------------------------------------------- |
| `IntentFrame`      | clarified human, issue, schedule, or Chronicle-triggered intent | agent/capsule planning docs                 | typed artifact with assumptions and subject hints           |
| `Subject`          | governed semantic object                                        | Tao and subject-transition docs             | one owner and one proof closure                             |
| `Contract`         | portable obligation                                             | OpenSpec, package contracts, data contracts | source of semantic authority                                |
| `ArtifactEnvelope` | normalized content-addressed unit                               | current artifact and CAS patterns           | source refs, digest, compiler id, source map, evidence refs |
| `IR`               | portable lowering ABI                                           | pipeline IR and design-prep target          | complete taxonomy across both rails                         |
| `Transition`       | governed movement over subjects                                 | kernel specs and governance contracts       | effectful plan with proof and rollback policy               |
| `EffectProgram`    | executable DI-Effect program                                    | `Effect` and `Computation`                  | standard style for runners, services, CLI, adapters         |
| `Backend`          | selected mechanism behind membrane                              | provider boundary specs                     | mature frameworks by role                                   |
| `EvidenceBundle`   | replayable witness                                              | local filesystem evidence closure           | typed bundle with bounded refs                              |
| `ChronicleFact`    | judged execution fact                                           | Chronicle doctrine                          | only accepted memory                                        |
| `EvolutionIntent`  | compaction, repair, migration, or promotion intent              | Tao evolution loop                          | generated from repeated evidence patterns                   |

New first-class nouns require a deletion argument. They must remove a parallel concept, collapse
duplication, or express a missing semantic category.

## Full IR Taxonomy

### System Rail IR

| IR                 | Owns                                                        | Allowed backends                                             | Forbidden ownership                    |
| ------------------ | ----------------------------------------------------------- | ------------------------------------------------------------ | -------------------------------------- |
| `IntentIR`         | clarified intent, assumptions, ambiguity, subject hints     | chat importers, issue adapters, MCP, schedule triggers       | hidden prompt memory                   |
| `SubjectGraphIR`   | owner surfaces, proof closures, dependency edges            | repo scanners, Pants target graph, semantic graph projection | filesystem search as authority         |
| `PolicyIR`         | small predicates and guardrails                             | CEL, bounded Python, OPA only at perimeter                   | provider-native policy as core         |
| `OpenSpecChangeIR` | normative change delta and acceptance examples              | OpenSpec CLI, docs projection                                | alternate SDD lifecycle owner          |
| `ProofGraphIR`     | changed-scope proof, target selection, proof seeds          | Pants, pytest, Ruff, type gates, Hypothesis, benches         | ad hoc shell selection                 |
| `TransitionPlanIR` | ordered governed transition with reuse decision             | direct DI-Effect, Temporal, Dagger                           | runtime workflow as semantic authority |
| `RolePlanIR`       | collaboration roles, leases, allowed paths, stop conditions | MCP, hosted agents, local agents                             | agent framework memory                 |
| `HandoffIR`        | continuation packet and residuals                           | capsules, workcells, agent packets                           | prose-only handoff                     |
| `ChronicleFactIR`  | accepted fact and evolution signal                          | Chronicle store, projections                                 | log sink or trace UI                   |

### Capability Rail IR

| IR                     | Owns                                                | Allowed backends                                                       | Forbidden ownership                 |
| ---------------------- | --------------------------------------------------- | ---------------------------------------------------------------------- | ----------------------------------- |
| `DataSourceIR`         | source identity, license, SLA, connectivity         | SeaTunnel, JDBC, API, FTP/SFTP, CDC bridges                            | connector config as authority       |
| `DatasetIR`            | dataset identity, schema, PIT, freshness, quality   | DolphinDB, Parquet, Iceberg bridge, OpenMetadata projection            | warehouse table as only truth       |
| `PipelineGraphIR`      | data topology and step dependencies                 | SeaTunnel, Temporal, Dagger, projection DAGs                           | scheduler DAG as authority          |
| `QueryIR`              | relational intent inside a pipeline segment         | Ibis, Substrait, SQLGlot, DuckDB, DataFusion, DolphinDB SQL/script     | universalizing query IR into all IR |
| `ExecutionIR`          | binding of one artifact to one runtime              | Temporal, SeaTunnel, DolphinDB, Polars, Ray, Rust, quality, serving    | vendor payload as authoring source  |
| `FeatureIR`            | feature identity, PIT join, lag/window/null policy  | Feast projection, Polars, DolphinDB, Python/Rust compute               | feature store as authority          |
| `LabelIR`              | target definition, horizon, leakage guard           | local compute, DolphinDB, ML tool projections                          | notebook output as authority        |
| `TrainingIR`           | training data, algorithm, seed, resources           | scikit-learn, XGBoost, LightGBM, PyTorch, Ray                          | ML registry lifecycle truth         |
| `ModelIR`              | model artifact, metrics, model card, promotion rule | MLflow, W&B, registry projections, KServe/BentoML                      | registry state as authority         |
| `BacktestIR`           | universe, calendar, costs, slippage, constraints    | vectorbt, backtrader, zipline-like engines, custom Rust/Python kernels | engine-specific backtest semantics  |
| `SignalIR`             | signal meaning, freshness, confidence               | serving adapters, MCP tools, APIs                                      | service payload as authority        |
| `PortfolioRiskIR`      | allocation, risk, compliance, stress constraints    | risk engines, DolphinDB, Python/Rust compute                           | broker or OMS as authority          |
| `ServiceBoundaryIR`    | API, SDK, MCP, gRPC, HTTP, Flight SQL boundary      | Smithy, TypeSpec, OpenAPI, Buf/Protobuf, gRPC                          | transport schema as authority       |
| `CarrierPublicationIR` | file/protocol publication contract                  | Arrow, Parquet, Zarr, Icechunk, safetensors, Arrow IPC, Flight SQL     | carrier as semantic owner           |
| `NativeHotPathIR`      | layout, dtype, update epoch, memory sharing, fences | Rust mmap/shared memory, NumPy memmap, Arrow IPC mmap, safetensors     | raw file conventions                |
| `EvidenceIR`           | lineage, telemetry, quality, provenance refs        | OpenLineage, OTel, OpenMetadata, optional GX/Soda/Pandera probes       | dashboard or portal fact            |

### Query IR Clarification

Ibis, Substrait, SQLGlot, DuckDB plans, DataFusion plans, and DolphinDB scripts are important, but
they occupy one band:

```text
Dataset or Feature Contract
  -> QueryIR
  -> ExecutionIR
  -> engine-specific plan or script
```

Ibis is best treated as a high-level QueryIR authoring/front-end candidate. Substrait is best
treated as a logical relational exchange artifact. Neither is the repo-wide IR center.

## Framework Role Map

| Domain                   | Selected or target role                                                                                                              | Terminal posture                                         |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------- |
| DI and effect substrate  | repo-native `Result`, `Effect`, `Computation`, injector                                                                              | semantic center; do not replace with external DI as core |
| normative change         | OpenSpec                                                                                                                             | lifecycle owner inside transition layer                  |
| small predicates         | CEL                                                                                                                                  | front-end to `RuleArtifactIR`                            |
| static contracts         | repo-owned typed contracts, bounded CUE, JSON Schema publication                                                                     | CUE accelerates high-repetition static contracts only    |
| service boundaries       | `ServiceBoundaryIR`, Smithy, TypeSpec, OpenAPI, Buf/Protobuf, gRPC                                                                   | generated boundaries; transport never owns meaning       |
| proof graph              | Pants                                                                                                                                | primary target after proof pilot and deletion test       |
| CI/CD logic              | Dagger                                                                                                                               | local/hosted delivery program; hosted YAML stays shell   |
| Python env               | uv and pixi                                                                                                                          | fast dependency and tool environment lanes               |
| Python proof             | Ruff, basedpyright or chosen type gate, pytest, Hypothesis                                                                           | proof executors behind repo commands                     |
| codemods                 | LibCST                                                                                                                               | structural migration proof tool                          |
| durable transitions      | direct DI-Effect for small work; Temporal for durable long work                                                                      | Temporal is backend, not Chronicle                       |
| ingest and CDC           | SeaTunnel Zeta primary, SeaTunnel on Flink and Flink CDC fallback, Debezium bridge                                                   | data movement mechanism                                  |
| warehouse and hot SoR    | DolphinDB primary, ClickHouse contingency                                                                                            | warehouse mechanism; contracts own meaning               |
| local SQL and parity     | DuckDB, DataFusion                                                                                                                   | local validation and acceleration only                   |
| dataframe compute        | Polars primary, pandas compatibility, Ray optional distribution                                                                      | compute handlers                                         |
| relational authoring     | Ibis, SQLGlot, Substrait                                                                                                             | QueryIR front-end and logical exchange                   |
| columnar ABI             | Arrow and Arrow IPC or Feather                                                                                                       | ABI and fast local carrier                               |
| durable tabular archive  | Parquet; Iceberg after the matching activation gate when multi-engine table semantics are mandatory                                  | cold exit and hybrid-cloud bridge                        |
| array/tensor publication | Zarr v3, Icechunk after the matching activation gate, safetensors for immutable tensor bundles                                       | carriers below contracts                                 |
| same-host hot arrays     | NumPy memmap/open_memmap or Rust mmap/shared memory                                                                                  | hot projection only                                      |
| metadata and catalog     | OpenMetadata                                                                                                                         | portal and collaboration projection                      |
| lineage                  | OpenLineage                                                                                                                          | evidence transport                                       |
| telemetry                | OpenTelemetry, Prometheus/Grafana projection                                                                                         | runtime witness and operations projection                |
| data quality             | repo `QualityCheckIR`, CEL, DolphinDB checks, optional GX/Soda/Pandera probes                                                        | quality meaning stays repo-owned                         |
| ML registry              | MLflow, W&B, Neptune, ClearML as projections                                                                                         | `ModelContract` owns model authority                     |
| feature store            | Feast as projection/serving backend                                                                                                  | `FeatureContract` owns feature authority                 |
| model serving            | FastAPI, gRPC, BentoML, KServe, Seldon                                                                                               | generated from `ServiceBoundaryIR` and `ModelContract`   |
| backtesting              | vectorbt/backtrader/zipline-like engines plus native kernels                                                                         | execute `BacktestIR`, do not own assumptions             |
| native hot path          | Rust, PyO3, maturin, arrow-rs, DataFusion, memmap/shared-memory crates                                                               | first-class provider rail for profiled hot spots         |
| agent bridge             | MCP                                                                                                                                  | generated context and tool projection                    |
| agent front ends         | OpenAI Agents SDK, Codex, Copilot coding agent, LangGraph, Pydantic AI, ADK, AutoGen, CrewAI, Semantic Kernel, LangChain, LlamaIndex | adapters below `RolePlan`; none own task authority       |

Promotion requires:

1. role membrane;
1. deletion target;
1. proof evidence;
1. performance measurement;
1. human DX note;
1. agent UX and token-budget note;
1. rollback path; and
1. warm alternate or cold exit substrate.

## Native Hot-Path And Carrier Ruling

### What The PoCs Show

The local PoC pack under `/tmp/di-effect-framework-poc/results/` supports this bounded conclusion:

1. Zarr is not a strict upper replacement for `numpy.memmap` for same-host dense mutable
   multi-reader alpha consumption.
1. Zarr is stronger as a durable governed N-dimensional array carrier with metadata and chunking.
1. raw `numpy.memmap` and `.npy` `open_memmap` keep the OS mmap advantage for dense contiguous local
   reads, but are semantically weak without a governed manifest.
1. Arrow IPC mmap is strong for tabular columnar shared artifacts.
1. safetensors is strong for immutable self-contained tensor bundles with metadata.

The large local PoC showed dense memmap-style row reads staying far ahead of Zarr row chunks in the
tested same-host case. This is evidence for the role split, not a universal benchmark.

### Terminal Hot-Path Architecture

The upper replacement for ad hoc memmap is not "Zarr everywhere." It is a governed hot publication
contract:

```text
NativeHotPathIR
  -> HotMatrixPublication
  -> epoch manifest
  -> carrier-specific payload
  -> fence or atomic swap protocol
  -> EvidenceBundle
  -> ChronicleFact
```

Carrier selection:

| Boundary                                   | Carrier                                                           |
| ------------------------------------------ | ----------------------------------------------------------------- |
| mutable same-host dense ndarray projection | raw mmap, `.npy` `open_memmap`, or Rust mmap/shared memory        |
| immutable self-contained tensor snapshot   | safetensors                                                       |
| same-host tabular columnar handoff         | Arrow IPC mmap or Feather                                         |
| durable governed N-D array publication     | Zarr v3                                                           |
| versioned object-store array evolution     | Icechunk over Zarr                                                |
| durable tabular archive and exit           | Parquet, then Iceberg when lakehouse table semantics are required |

The terminal contract around same-host mutable hot arrays should include:

1. subject id, contract hash, shape, dtype, order, dimensions, symbol/calendar version, and epoch;
1. writer id, update mode, fence strategy, and atomic publish rule;
1. content hash or chunk hash where feasible;
1. sequence-lock or read-copy-update semantics for partial refresh;
1. reader compatibility, freshness window, and stale-read policy;
1. evidence refs for refresh, validation, and consumer replay; and
1. a deletion test proving downstream factors can move to another carrier without semantic rewrite.

Rust belongs here as a first-class hot-path provider rail. It should not rewrite the semantic core.
It should implement profiled kernels, mmap/shared-memory handlers, Arrow/DataFusion acceleration,
checksum/fence operations, and backtest or risk kernels behind `NativeHotPathIR` and DI-Effect
handlers.

## Capability Terminal Chain

The business rail must support quant data, lakehouse-style publication, hybrid cloud, ML, DL,
backtest, trading, batch, and stream through one governed chain:

```text
DataSourceContract
  -> DatasetContract
  -> FeatureContract
  -> LabelContract
  -> TrainingContract
  -> ModelContract
  -> BacktestContract
  -> SignalContract
  -> PortfolioContract / RiskContract
  -> ServiceBoundary
  -> Evidence
  -> Chronicle
```

### Quant Data And Lakehouse

The selected path is warehouse-first, not lakehouse-first:

1. SeaTunnel lands batch, CDC, file, JDBC, and stream inputs under source and dataset contracts.
1. DolphinDB is the hot quant warehouse and PIT system of record.
1. Arrow is the in-memory ABI.
1. Parquet object storage is the durable tabular archive and warehouse exit.
1. Iceberg becomes the first lakehouse table bridge only when hybrid-cloud or multi-engine table
   semantics become mandatory.
1. Zarr v3 and Icechunk cover durable arrays and tensors, not hot warehouse tables.

Hybrid cloud support is achieved by portable contracts, artifact envelopes, containerized proof and
delivery, object-store carriers, metadata/lineage/telemetry emission, and replayable Chronicle
evidence. It is not achieved by making the object store or table format the semantic owner.

### ML, DL, Backtest, And Trading

ML and DL are supported when model authority is:

```text
ModelContract + ModelArtifact + EvaluationEvidence + PromotionTransition + ChronicleFact
```

Feature stores, experiment trackers, registries, and serving frameworks are projections or handlers.
They may improve workflow, but they may not own feature identity, training evidence, promotion
rules, or rollback semantics.

Backtest and trading are supported when strategy authority is:

```text
BacktestContract
  -> MarketDataSnapshot
  -> FeatureSetSnapshot
  -> StrategyVersion
  -> Cost/Slippage/Risk Model
  -> BacktestRun
  -> PerformanceEvidence
  -> PromotionDecision
  -> ChronicleFact
```

Trading adapters, brokers, OMS/EMS integrations, and realtime services are effect handlers under
`SignalIR`, `PortfolioRiskIR`, and `ServiceBoundaryIR`. No trading backend owns strategy meaning or
risk acceptance.

### Batch And Stream Production

Batch and stream production are two runtime profiles over the same contracts:

1. batch jobs lower into SeaTunnel, DolphinDB execution, Temporal, Dagger, or local proof handlers;
1. stream jobs lower into SeaTunnel, Flink fallback, broker bridges, and freshness evidence;
1. checkpoints, watermark, ordering, replay, PIT, and idempotence stay in repo-owned contracts and
   execution IR; and
1. Chronicle receives judged transition facts, not raw runtime logs.

## Agentic Terminal Shape

The terminal agentic system is token-lean by construction.

Agents should not rediscover the repository by raw search. They should consume generated, bounded
artifacts:

| Artifact                  | Purpose                                               |
| ------------------------- | ----------------------------------------------------- |
| subject card              | owner, contract, proof closure, allowed roots         |
| intent frame              | goal, assumptions, ambiguity, acceptance hints        |
| role plan                 | dynamic roles, leases, allowed paths, stop conditions |
| transition capsule        | OpenSpec refs, implementation route, proof seeds      |
| workcell                  | current run outcome, evidence refs, residuals         |
| handoff packet            | continuation state without previous chat              |
| semantic graph projection | compact navigation for humans, MCP, and agents        |

MCP is the primary agent bridge because it can expose generated tools, resources, and prompts from
repo-owned authority. Agent frameworks compete below `RolePlan`. Hidden provider memory, hosted
session state, PR discussion, and IDE context are never authority.

Token, efficiency, performance, and quality improve only when:

1. capsules replace repo-wide search;
1. proof graph selection replaces broad test runs;
1. evidence refs replace inline log dumps;
1. role plans prevent overlapping edits;
1. framework membranes prevent re-litigating selections; and
1. Chronicle facts seed future cold starts.

## Whole-Repo Implementation Style Migration

The current repository has the right ingredients but inconsistent style. The migration target is:

```text
pure function
  -> Computation when dependencies are needed
  -> EffectProgram when environment and failure are explicit
  -> handler environment for side effects
  -> Result
  -> evidence
```

Apply this rewrite rule by surface:

| Surface         | Current risk                                          | Terminal rewrite                                             |
| --------------- | ----------------------------------------------------- | ------------------------------------------------------------ |
| CLI commands    | parser and command semantics coupled                  | CLI parses, service/effect program owns behavior             |
| runners         | sequencing and failure classification local to runner | runner invokes `TransitionPlanIR` or `EffectProgram`         |
| service classes | provider clients and semantic decisions mixed         | service is pure/effectful core; provider is injected handler |
| policy code     | TOML/JSON and Python predicates split authority       | config declares, compiler normalizes, rule engine evaluates  |
| adapters        | SDK payloads leak into domain decisions               | membrane maps artifact/IR to provider payload                |
| docs            | prose target lacks executable closure                 | docs link to OpenSpec, artifact, proof, and Chronicle        |
| tests           | broad or local-only proof selection                   | proof graph with subject-attached proof closure              |
| data pipelines  | pipeline, query, workflow, and provider configs drift | `PipelineGraphIR`, `QueryIR`, and `ExecutionIR` split roles  |

No large mechanical rewrite should begin before the style audit records:

1. pure core candidates;
1. effect-program candidates;
1. provider-handler candidates;
1. generated projection candidates;
1. local mechanism deletion candidates; and
1. proof closure per migrated subject.

## Full-Chain Landing Plan

### Phase 0: Freeze This Design As The Terminal Contract

Deliverables:

1. this blueprint in the authority chain;
1. a follow-up OpenSpec change for terminal architecture landing;
1. a design-prep absorption ledger that references this blueprint; and
1. explicit current-vs-target claim rules.

Proof:

1. docs registry/checks green;
1. no design-prep path family unaccounted for; and
1. no current implementation overclaim.

### Phase 1: OpenSpec And Subject Taxonomy

Deliverables:

1. `terminal-architecture` capability delta;
1. `ir-governance` expansion for system and capability IR;
1. subject-card schema for packages, docs, datasets, features, models, backtests, services, and hot
   projections; and
1. acceptance examples for role membranes and deletion tests.

Proof:

1. OpenSpec validation;
1. schema or fixture proof; and
1. subject resolution fixture covering both rails.

### Phase 2: Artifact Envelope And Source Maps

Deliverables:

1. canonical `ArtifactEnvelope`;
1. source refs, digest, compiler id, compiler version, normalized hash, and evidence refs;
1. artifact families for contracts, rules, transition plans, execution IR, service boundaries,
   carriers, and handoffs; and
1. migration path from current ad hoc payloads.

Proof:

1. serialization roundtrip;
1. stable hash fixtures;
1. source-map fixtures; and
1. deletion test against generated projections.

### Phase 3: DI-Effect Style Gate

Deliverables:

1. injected `EventBus` and `Clock` contracts for governance and capability runtime slices;
1. style guide and examples for `Declaration -> Artifact -> EffectProgram -> HandlerEnv -> Result`;
1. audit report classifying current runners, services, CLIs, policies, adapters, and data pipelines;
1. first migrated subject in Rail A and first migrated subject in Rail B; and
1. lint or policy checks that prevent new semantic logic inside parser shells or provider adapters.

Proof:

1. unit and contract tests;
1. effect-program fixtures;
1. deterministic event and time fixtures;
1. negative tests for boundary leaks; and
1. before/after deletion of local duplication.

### Phase 4: Framework Membrane Registry

Deliverables:

1. machine-readable role membrane records;
1. deletion tests for Pants, Dagger, Temporal, SeaTunnel, DolphinDB, OpenMetadata, OpenLineage,
   Arrow, Parquet, Zarr/Icechunk, Polars, DuckDB/DataFusion, and Rust hot path;
1. warm alternates and cold exits; and
1. provider package ownership map.

Proof:

1. membrane schema validation;
1. no global flat provider registry;
1. generated requirements/extras drift tests; and
1. framework removal dry-run for at least one role.

### Phase 5: Build, Proof, And Delivery Modernization

Deliverables:

1. Pants pilot for one package target, one test target, and one changed-proof profile;
1. Dagger pilot wrapping existing repo commands and evidence outputs;
1. uv/pixi bootstrap lane where epoch policy allows;
1. Rust/PyO3/maturin build lane for native hot-path proof; and
1. hosted CI as thin launcher.

Proof:

1. cold checkout proof;
1. changed-scope proof parity against existing scripts;
1. Dagger local-vs-hosted parity;
1. Rust wheel/build cache proof; and
1. evidence bundle refs.

### Phase 6: Native Hot-Path And Carrier PoCs

Deliverables:

1. `NativeHotPathIR` and `HotMatrixPublication` contract;
1. mmap/open_memmap baseline with governed manifest and atomic epoch swap;
1. Rust mmap/shared-memory prototype where profiling justifies it;
1. Arrow IPC mmap tabular handoff;
1. safetensors immutable tensor bundle;
1. Zarr v3/Icechunk durable array publication; and
1. Parquet/Iceberg cold exit bridge.

Proof:

1. multi-reader alpha-factor benchmark with representative shape and consumer count;
1. consistency test under partial refresh;
1. stale-read and freshness evidence;
1. metadata drift test; and
1. carrier replacement drill.

### Phase 7: Capability Golden Path

Deliverables:

1. `DataSourceContract -> DatasetContract -> FeatureContract` golden path;
1. SeaTunnel-to-DolphinDB ingest PoC;
1. PIT/freshness/quality proof;
1. Arrow/Parquet export;
1. OpenLineage, OTel, and OpenMetadata emission;
1. Chronicle fact; and
1. generated research/agent capsule.

Proof:

1. idempotent replay;
1. checkpoint recovery;
1. PIT leakage negative test;
1. data quality evidence; and
1. cold exit from DolphinDB-native storage to portable carriers.

### Phase 8: ML, DL, Backtest, Trading, And Serving

Deliverables:

1. `FeatureContract`, `LabelContract`, `TrainingContract`, `ModelContract`, `BacktestContract`,
   `SignalContract`, `PortfolioContract`, `RiskContract`, and `ServiceBoundaryIR`;
1. MLflow or equivalent projection only after `ModelContract`;
1. Feast projection only after `FeatureContract`;
1. backtest engine adapter under `BacktestIR`;
1. model/signal service under `ServiceBoundaryIR`; and
1. broker or trading adapters as effect handlers only.

Proof:

1. reproducible training;
1. model card and promotion evidence;
1. backtest replay;
1. risk constraint proof;
1. service contract tests; and
1. rollback path.

### Phase 9: Durable Transitions And Chronicle Closure

Deliverables:

1. direct DI-Effect path for short local transitions;
1. Temporal adapter for durable transitions;
1. compensation policy and replay policy;
1. Chronicle fact ingestion for system and capability runs; and
1. evolution-intent generation from repeated failures or duplication.

Proof:

1. deterministic replay where required;
1. compensation fixture;
1. failure-to-evidence conversion;
1. Chronicle fact validation; and
1. evolution loop test.

### Phase 10: Hybrid Cloud And Lakehouse Bridge

Deliverables:

1. object-store publication contract;
1. Parquet archive and Iceberg bridge when required;
1. Zarr/Icechunk array publication;
1. cross-cloud credential and secret membrane;
1. OpenMetadata/OpenLineage/OTel cross-environment publication; and
1. disaster recovery and cold-exit drills.

Proof:

1. replay from cold carriers;
1. warehouse replacement drill;
1. metadata rebuild from artifacts;
1. lineage rebuild from evidence; and
1. access and compliance evidence.

### Phase 11: Compression And Deletion

Deliverables:

1. remove or demote local mechanisms replaced by mature frameworks;
1. delete forwarding and alias shells forbidden by repo policy;
1. retire stale design-prep residue through the existing terminal absorption mechanism;
1. compact docs into parent routes and leaf rulings; and
1. update capsules, manifests, and Chronicle summaries.

Proof:

1. mechanism count reduction;
1. duplicate concept reduction;
1. package boundary checks;
1. docs uniqueness and registry checks; and
1. successful cold-start from generated capsules.

## Design-Prep Absorption Matrix

This matrix accounts for the retained design-prep material at family level. A future change that
discovers an unclassified path under these roots must treat it as a defect in this blueprint or in
the absorption ledger.

| Design-prep family                                                                            | Absorbed role in this blueprint                                                   | First landing route                                     |
| --------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------- |
| `docs/planning/ecosystem/eco-001-*`, `eco-004-*`, `eco-005-*`, `ecosystem-plan/*`             | ecosystem topology, package split, extension landscape, route compression         | Phase 1 and Phase 11                                    |
| `eco-006-modern-tooling-replacement-matrix.md`                                                | broad tooling candidate memory                                                    | Phase 4 framework membrane registry                     |
| `eco-007-dual-rail-framework-selection-and-reuse-doctrine.md`                                 | framework admission doctrine and DI-Effect coordinate system                      | Terminal laws and Phase 4                               |
| `eco-008-tao-kernel-compiler.md`                                                              | terminal kernel chain and object model                                            | Executive ruling and perfect object model               |
| `eco-008-terminal-operating-model-and-landing-masterplan.md`                                  | operating model, authority stack, declarative spine, package target               | full-chain landing plan                                 |
| `eco-008-framework-decision-ledger.md`                                                        | framework role map, alternatives, proof and deletion tests                        | framework role map and Phase 4                          |
| `eco-008-agentic-intent-delivery-spine.md`                                                    | intent-to-proof-to-Chronicle agent loop                                           | agentic terminal shape and system IR                    |
| `eco-008-human-multi-agent-collaboration-kernel.md`                                           | collaboration sessions, roles, leases, handoffs, conflict handling                | `RolePlanIR`, `HandoffIR`, capsules                     |
| `eco-008-worktree-tooling-confluence-and-route.md`                                            | worktree, IDE, MCP, and tool readiness                                            | Rail A delivery and agentic surfaces                    |
| `eco-008-quant-ml-capability-target-plan.md`                                                  | quant/ML business chain                                                           | capability terminal chain and Phase 8                   |
| `eco-008-landing-evidence-pack.md`                                                            | evidence and worktree handling                                                    | fact boundary and proof gates                           |
| `eco-008-wave0-first-subject-pilot.md`                                                        | first pilot pattern                                                               | Phase 3 and Phase 7 first slices                        |
| `docs/planning/archive/*`                                                                     | historical evidence only                                                          | no direct absorption; use only for conflict archaeology |
| `docs/guides/data-platform/quant-platform-target-architecture.md` and children                | selected data/quant target, stack planes, replacement doctrine                    | capability chain, framework map, Phase 7-10             |
| `framework-role-registry.md`                                                                  | selected role anchors, deletion tests, replacement contracts                      | Phase 4 registry and membrane records                   |
| `carrier-and-publication-contract.md`                                                         | carrier ladder and publication rules                                              | native hot-path and carrier ruling                      |
| `reality-baseline-and-gap-register.md` and children                                           | current-vs-target gap discipline                                                  | fact boundary and proof obligations                     |
| `data-platform-overview.md` and children                                                      | reading paths, substrate architecture, integration positioning                    | capability parent route and docs compression            |
| `platform-architecture-and-contracts.md`, `domain-modeling.md`, `metadata-policy.md`          | platform contract vocabulary and governance model                                 | IR taxonomy and subject-card schema                     |
| `ir-execution-architecture.md` and children                                                   | artifact model, execution mapping, workflow gaps                                  | full IR taxonomy and Phase 2                            |
| `data-integration-and-sql-transformation-selection/*`                                         | ingest, CDC, SQL transformation, operator surface                                 | SeaTunnel/DolphinDB/QueryIR decisions                   |
| `connectors.md`, `connectors/**`                                                              | connector scenarios, SQL/DolphinDB, distributed compute, storage and edge bridges | `DataSourceIR`, `DatasetIR`, provider membranes         |
| `pit-cdc.md`, `pit-cdc/**`                                                                    | PIT, CDC, checkpointing, recovery, A-share fundamentals examples                  | Dataset/Feature proof and Phase 7                       |
| `governance-observability.md`, `governance-observability/**`                                  | data map, lineage, evidence, access, quality metrics                              | EvidenceIR and OpenMetadata/OpenLineage/OTel map        |
| `operations.md`, `operations/**`                                                              | delivery, FinOps, hot-path SLA, incidents, reliability                            | Phase 5, Phase 6, and operations evidence               |
| `adapters.md`, `adapters/**`                                                                  | adapter contracts, packaging, tests, local parity                                 | provider membrane and deletion tests                    |
| `appendix.md`, `appendix/**`                                                                  | policy registry, examples, acceptance thresholds                                  | OpenSpec fixtures and proof thresholds                  |
| `feature-store-ml.md`                                                                         | feature and ML lifecycle                                                          | Phase 8 with Feast/MLflow as projections                |
| `reference-services.md`, `streaming-realtime.md`, `bi-consumption.md`, `data-apis-sharing.md` | service, streaming, BI, and sharing surfaces                                      | `ServiceBoundaryIR`, stream profiles, projections       |
| `implementation-kickoff.md`, `integration-recommendations.md`, `data-platform-fast-read.md`   | rollout shape and operator summary                                                | phase sequencing and first pilot selection              |

This blueprint intentionally absorbs the quarry as target design and landing constraints. It does
not copy quarry files into current authority surfaces.

## Immediate Next Work Items

1. Open an OpenSpec change named `terminal-architecture-landing` or equivalent.
1. Add an IR taxonomy spec delta covering `IntentIR`, `SubjectGraphIR`, `TransitionPlanIR`,
   `ExecutionIR`, `CarrierPublicationIR`, `NativeHotPathIR`, and `EvidenceIR`.
1. Add runtime and package-isolation requirements proving whole-repo DI-Effect grammar, EventBus,
   Clock, and package topology convergence before broad code movement.
1. Add a framework membrane schema and first records for Pants, Dagger, Rust hot path, Arrow,
   Parquet, Zarr, and SeaTunnel/DolphinDB.
1. Run a style audit over CLI, runners, services, policy, adapters, and data pipelines.
1. Convert one Rail A subject and one Rail B subject end to end through the DI-Effect style.
1. Promote the hot-path PoC into a tracked proof pack with representative alpha-consumer shapes.
1. Keep design-prep retired as a physical branch/worktree and route every remaining family through
   implementation, queueing, deferral, or rejection by the existing terminal absorption workflow.

## Acceptance Criteria

The terminal plan is acceptable only when all of the following hold:

1. no framework is promoted without a role membrane and deletion test;
1. no vendor or carrier owns semantic authority;
1. every new behavioral claim has OpenSpec, artifact, proof, and evidence closure;
1. every agent-facing surface is generated from capsules, cards, workcells, or semantic graph
   projections;
1. every hot-path optimization has benchmark and consistency evidence;
1. design-prep target material is accounted for through this blueprint and the absorption ledger;
1. current support claims remain separated from target design; and
1. the repository becomes structurally simpler as capability grows.
