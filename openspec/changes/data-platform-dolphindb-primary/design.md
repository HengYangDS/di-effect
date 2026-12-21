# Design: Declare DolphinDB Primary, CDC Ingest and the Lakehouse Export in data-platform

## Context

DR-0060 defines the accepted target: two authorities by interval, DolphinDB as the primary
warehouse, system of record and compute hub for the service window, DuckLake as the open lakehouse
for exported older history, raw ODS, cross-source comparison and revision, and research-derived
data, with CDC and stream tables as the ingest mechanism. DR-0064 keeps ClickHouse as the primary
warehouse candidate only when DolphinDB is not used, so DR-0060 stays in force for this target.

The `data-platform` specification predates DR-0060. `DolphinDB Primary System Of Record` says the
lake is archive, replay or interchange only; `SeaTunnel Primary Ingest Plane` names SeaTunnel with
Zeta, Flink and Debezium profiles; `Support Claims State Current Or Target Status` uses SeaTunnel as
its example of a target centre. The target contract in `target_architecture.py` pins the same
SeaTunnel claims. The lakehouse exporter, the warm-back and the DolphinDB and ClickHouse connectors
already exist with unit, integration and service tests.

## Goals / Non-Goals

**Goals.** The `data-platform` specification states DR-0060's target as requirements whose
scenarios name tests that exist. The target contract declares the same target as data, and its
validation reports a contract that departs from it. The documentation that describes the target
names it as the contract declares it.

**Non-Goals.** No change to the exporter, the warm-back, the lakehouse encoding, the connectors or
their tests. No requirement here for the lake-side tables that `research-lake`, `research-factors`
and `archive-lake` own; DR-0060's sequence places those in the next delta Changes. No measurement of
the open gates (Orca throughput, checkpoint recovery, licence, OIDC, HA stream write rate, cross-host
latency); the DolphinDB-side gate Change precedes this one in the sequence and records its results
in a decision record.

## Decisions

### 1. Two authorities replace the single primary and the archive-only lake

`DolphinDB Primary System Of Record` is modified rather than removed so the DolphinDB obligation
stays bound to its existing acceptance tests. Its text now states that DolphinDB owns the service
window and the lake owns the exported older history, with one authority per interval. The one-way
exchange (export, on-demand warm-back, hot-path fallback, bulk landing in the lake first) is stated
in the same requirement: DR-0060 puts it in the first decision, and it belongs to the warehouse's
role, not to a separate capability.

### 2. Ingest is stated by mechanism and source

`SeaTunnel Primary Ingest Plane` is removed and `CDC And Stream Tables Ingest` is added. Each
mechanism DR-0060 names becomes a declared value in the target contract, so the scenarios assert
values by equality and a changed value fails validation with a message naming the rule:

| Contract field           | Declared value                                                                                                                                                                                                                        |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `open_lakehouse`         | `ducklake`; fallback `iceberg-v2`                                                                                                                                                                                                     |
| `warehouse_engines`      | `tsdb`, `pkey`, `iot`, `olap`, `imoltp` (optional), `vectordb`, `textdb`, each with its role                                                                                                                                          |
| `tiered_storage_options` | `hoursToColdVolume`, `retentionHours`                                                                                                                                                                                                 |
| `stream_ingress`         | entry `ha-stream-table`; runtime `orca`; exactly-once `keyed-public-stream-tables`; HA write `at-least-once-key-deduplicated`                                                                                                         |
| `cdc_ingress`            | `mysql` `subscribeBinlog` into PKEY and an append-only change table; `postgresql` and `oracle` Debezium and Kafka into PKEY; `lake-tables` `table_changes` with persistent cursors; `files-object-storage-apis` Duckle at-least-once  |
| `lake_exchange`          | export `dolphindb-to-lake`; cut `closed-trading-day`; transport `arrow-python-api-pull`; cursor `high-water-mark-and-fingerprint`; retention `delete-past-window-after-export-reconciliation`; warm-back `on-demand-never-dual-write` |

The contract is target data only. The exporter's manifest table name, expiry and encoding literals
stay owned by `di_effect_data.io.storage.lakehouse`, and the tests of that package's behaviour are
the acceptance of the export and warm-back requirements; the contract does not restate them.

### 3. Role membranes name the selected frameworks of DR-0060

The `membrane.data.ingest.seatunnel` membrane is replaced by `membrane.stream.orca` (framework
`orca`, role `intraday-stream-graph-runtime`) and `membrane.data.lakehouse.ducklake` (framework
`ducklake`, role `open-lakehouse-history`). The DolphinDB membrane's fallback becomes the hot path
reading the lake directly and its warm alternate the warm-back. The OpenMetadata and Polars
membranes stay as they are.

### 4. Validation states each rule once

`validate_quant_platform_target_architecture` checks the lakehouse and its fallback, the engine
role map, the tiered-storage options, the stream ingress values, the CDC ingress map and the lake
exchange in its own private helper beside the existing plane, compute-role, query-boundary, artifact
and membrane checks. Each helper returns the issues for its own values; the stream ingress and lake
exchange helpers also refuse an undeclared key, and one parametrized test changes each checked
declaration once. The peer-warehouse test keeps its two existing issues.

### 5. The lakehouse export and warm-back requirements bind the landed tests

The new requirements describe behaviour the `lake-export-warmback` Change already built and tested,
so their acceptance lines name those existing tests: the reset, repeat, revision and refusal
scenarios of `test_export.py`, the encoding round trip and order checks of `test_encoding.py`, the
DolphinDB lake source and warm-back target checks of `test_dolphindb_lakehouse.py`, the warm-back
scenarios of `test_warmback.py`, the ClickHouse holder checks of `test_clickhouse_lakehouse.py`,
and the real catalog tests of `tests/integration/di_effect_data/test_ducklake_lakehouse.py`.

### 6. Documentation follows the contract

The blueprint's target statements and its sentence about what the target record names change to
the DR-0060 target; the claims test derives the role names it expects from the contract and checks
them in the sentence that names `quant_platform_target_architecture()`, so the two cannot drift
silently. The evaluation note's sentence about the target record is updated the same
way. The blueprint's "What Exists Today" table keeps its eleven rows.

## Alternatives Rejected

- **Keep `SeaTunnel Primary Ingest Plane` as a secondary ingest option.** DR-0060 makes CDC and
  stream tables the ingest mechanism throughout; keeping a second primary would leave two owners for
  one role.
- **Declare the target only in prose, without contract fields.** The existing contract and its
  validation are what make the target falsifiable; without fields the new requirements would rest on
  documents alone.
- **Restate the manifest table name, expiry and lake encoding in the target contract.** Those
  literals have one owner in `di_effect_data.io.storage.lakehouse`; a copy in the contract would be a
  second source.

## Risks / Trade-offs

- `to_dict()` drops `primary_ingest` and `ingest_engine_policy` and bumps the schema version to
  `di-effect.quant-target-architecture.v2`. No tracked consumer outside the platform package reads
  those keys; the tree has no persisted payload of version 1.
- The export and warm-back requirements bind tests in the `ducklake` integration session and the
  default unit session; the spec-acceptance check only requires the named tests to exist, and the
  full check runs the unit tests they name.

## Migration Plan

No persisted state or runtime path changes. The contract, its tests, the specification delta and the
two documents land together; the main specification takes the delta when the Change is archived.
