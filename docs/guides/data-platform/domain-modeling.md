# Data Domain and Business Domain Modeling

- **Doc ID**: DOC-DATA-045
- **Status**: Active
- **Owner**: Architecture Committee
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

> **Section Goal**: Define the canonical domain model for a multi-market quant data platform with
> PIT semantics.

This document establishes the SSOT for data-domain and business-domain modeling. It is designed for
multi-market, multi-asset, multi-frequency data, with point-in-time correctness as a first-class
requirement. It avoids environment-variable-based time control and instead mandates explicit run
context metadata.

## Scope and Non-Goals

> **Section Goal**: Make the modeling boundary explicit and MECE.

**In scope**:

- Reference data (assets, instruments, listings, symbology).
- Market data (bars, snapshots, trades, sessions).
- Fundamentals (financial statements, corporate actions).
- Derived data (features, factors, signals).
- Business objects (backtest, portfolio, execution).
- PIT semantics and run context.
- Derivatives and funds (futures, options, ETF).
- FX and crypto instruments.

**Out of scope**:

- Vendor-specific schema quirks (handled in adapters).
- UI and BI tooling details are in [Data Platform - BI and Consumption](bi-consumption.md).
- Real-time streaming internals are in [Data Platform - Streaming and Real-time](streaming-realtime.md).

______________________________________________________________________

## Design Principles

> **Section Goal**: State the unified paradigm and extensibility rules.

Principles:

- **Instrument-first**: all tradable items are `Instrument` with `instrument_type`.
- **Asset vs Instrument**: Asset is the economic entity; Instrument is tradable contract.
- **Market-aware**: calendar, venue, currency, and session are explicit.
- **PIT by default**: `effective_time` + `as_of` always available.
- **Extension-safe**: new asset classes add type fields, not new base entities.

______________________________________________________________________

## Time Semantics and PIT

> **Section Goal**: Standardize time dimensions and their usage.

| Time Dimension   | Meaning                                  | Source        | Used For         |
| ---------------- | ---------------------------------------- | ------------- | ---------------- |
| `effective_time` | When the data is valid in business terms | Source system | PIT query        |
| `system_time`    | When the data entered the platform       | Ingestion     | Audit and replay |
| `as_of`          | The query evaluation time                | RunContext    | PIT query        |
| `event_time`     | Event timestamp (ticks, trades)          | Source system | Streaming        |

Rules:

- PIT queries require `as_of` and select data where `effective_time <= as_of`.
- `system_time` never replaces `effective_time`; it only drives backfill and audit.
- Env vars are **not** a valid carrier for PIT or `as_of`; use `RunContext`.

Reference: [`pit-cdc/foundations.md`](pit-cdc/foundations.md) and [`pit-cdc/cdc-merge-and-checkpointing.md`](pit-cdc/cdc-merge-and-checkpointing.md).

______________________________________________________________________

## Run Context (SSOT)

> **Section Goal**: Replace env-driven time control with explicit metadata.

RunContext is required for PIT-sensitive and multi-market pipeline runs. It is recorded into a
RunManifest and propagated to all steps. Use `run.context.required=true` (or
`pipeline(..., require_run_context=True)`) in pipeline metadata to enforce the requirement.

| Field             | Type     | Required | Purpose                             | Example            |
| ----------------- | -------- | -------- | ----------------------------------- | ------------------ |
| `run_id`          | str      | Yes      | Traceability                        | `run_20260205_001` |
| `mode`            | str      | Yes      | `backfill`, `replay`, `incremental` | `backfill`         |
| `as_of`           | datetime | Yes      | PIT evaluation time                 | `2024-12-31`       |
| `market`          | str      | Yes      | Market identifier                   | `CN-A`             |
| `asset_class`     | str      | Yes      | Asset class                         | `equity`           |
| `frequency`       | str      | Yes      | Data frequency                      | `1d`               |
| `universe_id`     | str      | Yes      | Universe reference                  | `CSI300`           |
| `calendar_id`     | str      | Yes      | Trading calendar                    | `SSE`              |
| `symbology_id`    | str      | Yes      | Symbology map                       | `INTERNAL_V1`      |
| `dataset_version` | str      | No       | Dataset pin                         | `v3`               |
| `session_id`      | str      | No       | Session profile                     | `CN_DAY`           |

`RunManifest` includes the RunContext plus execution metadata (inputs, outputs, checkpoints).

______________________________________________________________________

## Domain Architecture Overview

> **Section Goal**: Show the core entities and boundaries.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Ref["Reference"]
 direction TB
 Asset["Asset"]
 Sym["Symbology"]
 Cal["Calendar"]
 Univ["Universe"]
 end
 subgraph Market["Market Data"]
 direction TB
 Bar["Bar"]
 Tape["Trade"]
 Fund["Fundamental"]
 end
 subgraph Derived["Derived"]
 direction TB
 Feature["Feature"]
 Factor["Factor"]
 end
 subgraph Biz["Business"]
 direction TB
 Signal["Signal"]
 Port["Portfolio"]
 Back["Backtest"]
 end
 subgraph Run["Run Context"]
 direction TB
 AsOf["As-of time"]
 Eff["Effective time"]
 Sys["System time"]
 end
 Asset --> Sym
 Asset --> Univ
 Cal --> Bar
 Bar --> Feature --> Factor
 Fund --> Factor
 Factor --> Signal --> Port --> Back
 AsOf --> Bar
 AsOf --> Fund
 Sys --> Back
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class Asset,Sym,Cal,Univ layer1
 class Bar,Tape,Fund layer2
 class Feature,Factor,Signal,Port,Back layer3
```

______________________________________________________________________

## Data Domain Model (SSOT)

> **Section Goal**: Define core data entities and invariants.

| Entity         | Keys                                 | PIT Fields       | Notes                   |
| -------------- | ------------------------------------ | ---------------- | ----------------------- |
| `Market`       | `market_id`                          | N/A              | Jurisdiction + regime   |
| `Venue`        | `venue_id`                           | N/A              | Exchange or venue       |
| `Currency`     | `currency_code`                      | N/A              | ISO code                |
| `Asset`        | `asset_id`                           | `effective_time` | Economic entity         |
| `Instrument`   | `instrument_id`                      | `effective_time` | Tradable contract       |
| `Listing`      | `listing_id`                         | `effective_time` | Market-specific listing |
| `SymbologyMap` | `symbology_id` + `symbol`            | `effective_time` | Vendor to internal      |
| `Calendar`     | `calendar_id`                        | N/A              | Trading days/sessions   |
| `Session`      | `calendar_id` + `session_id`         | N/A              | Day/night sessions      |
| `Universe`     | `universe_id` + `asset_id`           | `effective_time` | Membership stream       |
| `Bar`          | `instrument_id` + `ts` + `frequency` | `effective_time` | OHLCV                   |
| `Fundamental`  | `issuer_id` + `period_end`           | `effective_time` | Financial statements    |

Invariants:

- `Asset` is the stable identifier; `Instrument` can change over time.
- `Listing` attaches venue, currency, and session semantics.
- `Universe` membership is **event-based** (add/remove with validity).
- `Session` controls intraday trading windows and bar alignment.

### Cross-Scenario Asset Identity and Contracts

> **Section Goal**: Keep asset identity and dataset contracts stable across data, ML, research, BI,
> and AI.

Key takeaways:

- Asset identity is shared; scenarios never redefine `asset_id` or `instrument_id`.
- Dataset identity is explicit and versioned; lineage binds to dataset ids, not ad-hoc filenames.
- Scenario overlays add metadata keys but do not change the core entity model.

| Contract layer   | Canonical identifiers                                  | Shared rule                                           |
| ---------------- | ------------------------------------------------------ | ----------------------------------------------------- |
| Asset identity   | `asset_id`, `instrument_id`, `listing_id`, `market_id` | Stable ids are SSOT and PIT-aware.                    |
| Dataset identity | `dataset.*` + `release.version`                        | Versioned datasets are the unit of lineage and audit. |
| Ownership        | `ownership.*`                                          | Responsible team is explicit and queryable.           |
| Scenario overlay | `feature.*`, `signal.*`, `bi.*`, `rag.*`               | Additive metadata only; no schema drift.              |

Notes:

- Backtests, training runs, and BI exports reference the same dataset ids for reproducibility.
- PIT correctness is enforced by `effective_time` + `as_of` in all scenarios.

______________________________________________________________________

## Unified Instrument Schema and Derivatives

> **Section Goal**: Provide a unified schema for all tradable contracts.

Core instrument fields (applies to all types):

| Field             | Required | Notes                                               |
| ----------------- | -------- | --------------------------------------------------- |
| `instrument_id`   | Yes      | Stable internal id                                  |
| `asset_id`        | Yes      | Economic entity                                     |
| `instrument_type` | Yes      | `equity`, `etf`, `future`, `option`, `fx`, `crypto` |
| `market_id`       | Yes      | Market / jurisdiction                               |
| `venue_id`        | Yes      | Exchange / venue                                    |
| `base_currency`   | Yes      | Base currency                                       |
| `quote_currency`  | Yes      | Quote currency                                      |
| `tick_size`       | Yes      | Price granularity                                   |
| `lot_size`        | Yes      | Trade unit                                          |
| `effective_time`  | Yes      | PIT                                                 |

Type-specific fields:

| Instrument Type | Required Fields                                                           | Notes                        |
| --------------- | ------------------------------------------------------------------------- | ---------------------------- |
| `equity`        | `listing_id`, `share_class`                                               | Primary listing              |
| `future`        | `underlying_id`, `expiry`, `contract_size`, `multiplier`, `exchange`      | Supports roll rules          |
| `option`        | `underlying_id`, `expiry`, `strike`, `option_type`, `multiplier`, `style` | Chain is series of strikes   |
| `etf`           | `underlying_id`, `primary_listing`, `creation_unit`, `basket_version`     | Basket changes are PIT-aware |
| `fx`            | `base_currency`, `quote_currency`, `settlement`, `lot_size`               | 24x5 sessions                |
| `crypto`        | `base_asset`, `quote_asset`, `venue_id`, `lot_size`                       | 24x7 sessions                |

Rules:

- All asset classes share the same `Instrument` base.
- Futures and options are modeled as `Instrument` with `instrument_type`.
- Options require explicit `option_type` and `style` for correct payoffs.
- ETF basket metadata is versioned and time-bounded.

### Multi-Asset Partitioning and Field Extensions (Minimal)

> **Section Goal**: Keep partitioning and PIT requirements consistent across assets.

| Asset class | Field extensions                         | Partition hint  | PIT/consistency note                            |
| ----------- | ---------------------------------------- | --------------- | ----------------------------------------------- |
| Equity      | `sym`, `adj_factor`, `suspend_flag`      | `date+sym`      | adjust factors + suspensions must be replayable |
| Futures     | `inst_id`, `expiry`, `roll_tag`          | `date+inst_id`  | continuous/roll rules must be pinned            |
| Options     | `opt_id`, `strike`, `call_put`, `expiry` | `date+opt_id`   | strike/expiry views remain consistent           |
| FX          | `ccy_pair`, `venue`, `quote_type`        | `date+ccy_pair` | 24x5 sessions via calendar mapping              |
| Index       | `index_id`, `member_set`, `weight`       | `date+index_id` | membership changes are PIT-traceable            |

Notes:

- Trading calendar and timezone mapping are owned by `Calendar` and `Session`.
- Keep asset identifiers consistent across vendors and internal symbology.

______________________________________________________________________

## Session and Intraday Semantics

> **Section Goal**: Define how intraday and multi-session data align to time.

| Concept       | Definition                           | Notes                   |
| ------------- | ------------------------------------ | ----------------------- |
| Session       | Trading window for a market          | Supports night sessions |
| Bar alignment | Bar boundaries tied to session clock | Time zone normalized    |
| Minute bars   | `1m`, `5m`, `15m`, `30m`, `60m`      | Must respect breaks     |
| Snapshot      | Event-time state                     | Used for depth/quote    |

Rules:

- Intraday bars must be derived with calendar and session rules.
- A market can have multiple sessions per trading day.
- `event_time` is preserved for tick/snapshot; `as_of` governs PIT queries.

______________________________________________________________________

## Symbology, Calendar, Universe

> **Section Goal**: Make cross-market semantics explicit.

**Symbology**:

- `symbology_id` points to a mapping set with versioning.
- Mappings are time-bounded (`effective_time`) to preserve PIT correctness.

**Calendar**:

- Calendars are **market-level**, not global.
- `calendar_id` ties to timezone, sessions, and ad-hoc closures.

**Universe**:

- Membership changes are stored as events with validity intervals.
- `Universe` must be PIT-queryable for any `as_of`.

Service contracts and interfaces are defined in
[Reference Services (Calendar, Symbology, Universe)](reference-services.md).

______________________________________________________________________

## Business Domain Model

> **Section Goal**: Define the core business objects for quant workflows.

| Entity          | Keys           | Inputs                     | Output        |
| --------------- | -------------- | -------------------------- | ------------- |
| `FactorSpec`    | `factor_id`    | `Feature`                  | `Factor`      |
| `SignalSpec`    | `signal_id`    | `Factor`                   | `Signal`      |
| `PortfolioSpec` | `portfolio_id` | `Signal`                   | `Portfolio`   |
| `BacktestRun`   | `run_id`       | `Portfolio` + `RunContext` | `Performance` |

Rules:

- Factors are **cross-sectional** by default; time-series factors are explicit.
- Business artifacts must embed `run_id` and `as_of`.

______________________________________________________________________

## Universe Construction and Composition

> **Section Goal**: Provide deterministic, auditable universe building.

Universe construction modes (MECE):

| Mode        | Inputs                | Output     | Notes                      |
| ----------- | --------------------- | ---------- | -------------------------- |
| Index-based | `index_id`, `as_of`   | membership | PIT by constituent history |
| Rules-based | filters + constraints | membership | Liquidity, size, sector    |
| Curated     | explicit list         | membership | Manual overrides           |
| Composite   | union/intersect       | membership | Cross-market universes     |

Rules:

- Universe is built from **events**, not static lists.
- Composite universes must retain provenance (source universe + rule).
- Overrides are tracked as events with reasons and validity windows.

______________________________________________________________________

## Multi-Market and Multi-Frequency Dimensions

> **Section Goal**: Define canonical dimension keys.

| Dimension   | Canonical Key | Notes                                               |
| ----------- | ------------- | --------------------------------------------------- |
| Market      | `market`      | `CN-A`, `US`, `HK`                                  |
| Asset class | `asset_class` | `equity`, `etf`, `future`, `option`, `fx`, `crypto` |
| Venue       | `venue`       | `SSE`, `SZSE`, `NYSE`                               |
| Currency    | `currency`    | `CNY`, `USD`, `HKD`                                 |
| Frequency   | `frequency`   | `1d`, `1h`, `1m`, `tick`, `snapshot`                |

Dimension keys are **always** part of RunContext or dataset metadata.

______________________________________________________________________

## Frequency Coverage and Data Types

> **Section Goal**: Clarify primary vs secondary scenarios.

| Priority  | Frequency          | Data Types         | Notes                |
| --------- | ------------------ | ------------------ | -------------------- |
| Primary   | `1m` to `1d`       | bars, fundamentals | Main platform target |
| Secondary | `tick`, `snapshot` | trades, order book | Optional extensions  |

Rules:

- Minute and daily bars are first-class.
- Tick/snapshot are supported but not required for all workflows.

______________________________________________________________________

## Constraints and Automation

> **Section Goal**: Enforce strong constraints with high automation.

Hard constraints:

- No overlapping `effective_time` windows for a given `(instrument_id, field)`.
- Symbol mappings must be unique per `as_of` for a `(symbology_id, symbol)`.
- Universe membership events must be **orderable** and **idempotent**.
- Session rules must cover all intraday bars to prevent silent gaps.

Automation targets:

- Precompute **calendar windows** and **universe snapshots** for fast PIT queries.
- Auto-detect roll points for futures based on rule registry.
- Auto-generate `as_of` validation checks in the pipeline compiler.

______________________________________________________________________

## CSV Format Control (Design Baseline)

> **Section Goal**: Provide a uniform CSV option model across engines.

CSV is treated as a dialect-driven format with a single SSOT structure.

| Field            | Default | Purpose                 | Notes                       |
| ---------------- | ------- | ----------------------- | --------------------------- |
| `delimiter`      | `,`     | Column separator        | Single char                 |
| `quotechar`      | `"`     | String quoting          | Single char                 |
| `escapechar`     | `\\`    | Escape for `QUOTE_NONE` | Single char                 |
| `quoting`        | `none`  | Quoting mode            | none/minimal/all/nonnumeric |
| `lineterminator` | `\n`    | Line break              | Normalize LF                |

Rules:

- CSV options are normalized once and mapped into pandas/polars/stdlib.
- `CSVOptions` is SSOT; adapters only translate.

______________________________________________________________________

## Integration with DSL and Spec

> **Section Goal**: Anchor the domain model to the execution layer.

- `PipelineSpec` and `StepSpec` accept `run_context`.
- `run.context.required=true` (or `require_run_context=True`) enforces `run_context` for
  PIT-sensitive steps.
- Environment variables are reserved for secrets and infra config.

Reference: [Data Platform - DSL Core](dsl.md) and [Data Platform - Spec/Plan/Runner
Architecture](spec-plan-runner.md).

______________________________________________________________________

## Version History

| Version | Date       | Notes                                                                  |
| ------- | ---------- | ---------------------------------------------------------------------- |
| 0.7     | 2026-02-08 | Add cross-scenario asset identity and dataset contract guidance        |
| 0.6     | 2026-02-05 | Add run.context.required enforcement note                              |
| 0.5     | 2026-02-05 | Add universe construction, hard constraints, and automation targets    |
| 0.4     | 2026-02-05 | Add unified instrument schema and primary/secondary frequency coverage |
| 0.3     | 2026-02-05 | Add RunContext asset_class/session_id and Session entity               |
| 0.2     | 2026-02-05 | Add derivatives, ETF, and intraday session modeling                    |
| 0.1     | 2026-02-05 | Initial data and business domain modeling baseline                     |
