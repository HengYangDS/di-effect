## REMOVED Requirements

### Requirement: SeaTunnel Primary Ingest Plane

**Reason**: DR-0060 makes CDC and DolphinDB stream tables the ingest mechanism: HA stream tables
and Orca for high-frequency data, MySQL binlog and Debezium with Kafka into PKEY for upstream
databases, `table_changes` inside the lake, and Duckle at-least-once for files, object storage and
APIs. SeaTunnel is no longer a selected target plane; the added requirement "CDC And Stream Tables
Ingest" states what replaces it.

**Migration**: The target contract in `di_effect_data.platform.target_architecture` replaces
`primary_ingest` and `ingest_engine_policy` with the stream ingress, CDC ingress and lake exchange
records. The repository held no SeaTunnel code, so no runtime changes with this removal.

## MODIFIED Requirements

### Requirement: DolphinDB Primary System Of Record

The data platform MUST treat DolphinDB as the primary warehouse, the primary system of record and
the compute hub for the service window on the selected quant-platform target path, and DuckLake as
the open lakehouse for the data whose authority is the lake. Each interval of history MUST have one
authority only, data MUST move one way from DolphinDB to the lake, and warm-back MUST be an
on-demand load and never a dual write.

#### Scenario: dolphindb is primary sor

- GIVEN the quant-platform target declares where the platform's data lands and lives
- WHEN the target contract is read
- THEN DolphinDB MUST be the primary warehouse and the primary system of record for the service
  window, including the first landing of minute-frequency and higher-frequency data, streaming
  computation, replay, factors, backtests and serving
- AND DuckLake MUST be the open lakehouse for exported older history, raw ODS landing,
  cross-source comparison and revision, and research-derived data
- AND each interval of history MUST have exactly one authority: DolphinDB for the service window
  and the lake for the exported older history
- AND Iceberg version 2 with Lakekeeper MUST remain the fallback lake format
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_selects_primary_planes,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_validation_rejects_peer_warehouse,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_each_changed_target_declaration_is_reported

#### Scenario: dolphindb serves the window through its engine roles and tiered storage

- GIVEN a workload of the service window is placed in DolphinDB
- WHEN the target contract declares the warehouse's engine roles and storage tiers
- THEN the target MUST bind one engine role per data shape: TSDB for ticks, snapshots, bars and
  narrow factor tables; PKEY for reference data, entity mapping and CDC mirrors; IOT for latest
  values and state; OLAP for long-period aggregates and wide daily or financial tables; IMOLTP as
  an optional engine for simulated trading; VectorDB and TextDB for vector and text retrieval
- AND tiered storage MUST use DolphinDB's `hoursToColdVolume` and `retentionHours` options, with a
  migrated cold volume read-only in DolphinDB's own format
- AND a DolphinDB partition past the service window MUST be deleted only after its export to the
  lake and the checksum reconciliation that makes the lake its authority
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_the_target_declares_the_dolphindb_engine_roles_and_tiered_storage,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_a_changed_engine_role_map_is_reported

#### Scenario: the warehouse and the lake exchange data one way

- GIVEN data has an authority in DolphinDB or in the lake
- WHEN the platform moves data between the two stores
- THEN the export MUST flow only from DolphinDB to the lake
- AND the lake-to-DolphinDB direction MUST be a warm-back loaded on demand and MUST NOT be a dual
  write
- AND when DolphinDB does not qualify on the hot path, the hot path MAY read the lake directly
- AND low-frequency bulk data MAY land in the lake first and be loaded into DolphinDB for serving
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_the_lake_exchange_is_one_way_with_on_demand_warm_back,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_a_lake_exchange_with_a_second_writer_is_reported,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_each_changed_target_declaration_is_reported

### Requirement: Support Claims State Current Or Target Status

Data-platform documentation and command output MUST state, for each tool, runtime or platform centre
they name, whether its support is current or target design. A target-design selection MUST NOT be
presented as implemented support until tracked code and passing tests exist for it.

#### Scenario: selected target centers are not current support claims

- GIVEN a target design selects Orca, DuckLake, OpenMetadata or another future platform centre
- WHEN documentation or command output describes repository support
- THEN the claim MUST state whether the centre is current, target design or absent
- AND a target-design selection MUST NOT be presented as implemented support
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation,
  tests/unit/repository/test_data_platform_claims.py::test_the_blueprint_states_target_design_and_not_current_support

#### Scenario: gap registers bind target ambition to current code evidence

- GIVEN a data-platform target is stronger than the current implementation
- WHEN maintainers plan a landing slice
- THEN the plan MUST name the current code that will be extended
- AND it MUST name the missing test or runtime surface that keeps the target from being current
- Acceptance:
  tests/unit/repository/test_data_platform_claims.py::test_the_blueprint_pairs_each_target_with_current_code_and_the_missing_surface

## ADDED Requirements

### Requirement: CDC And Stream Tables Ingest

The data platform MUST ingest high-frequency data through DolphinDB HA stream tables and process
it with Orca as the intraday stream-graph runtime. It MUST capture upstream changes by CDC where the
source has one and ingest files, object storage and APIs through Duckle at-least-once. The target
contract MUST declare the stream ingress and the ingress mechanism of each source, and a target that
departs from them MUST fail validation.

#### Scenario: high-frequency data enters through HA stream tables and Orca

- GIVEN a high-frequency feed or intraday computation enters the warehouse
- WHEN the target contract declares the stream ingress
- THEN the entry MUST be a DolphinDB HA stream table
- AND the intraday stream-graph runtime MUST be Orca, with stream engines consuming the same
  stream tables
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_the_stream_ingress_names_ha_stream_tables_and_orca,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_a_non_orca_stream_runtime_is_reported,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_each_changed_target_declaration_is_reported

#### Scenario: Orca exactly-once holds only for keyed public stream tables

- GIVEN an Orca stream graph writes to public stream tables
- WHEN exactly-once delivery is claimed for the graph
- THEN every public stream table other than the source MUST be a keyed stream table
- AND the target contract MUST state that condition, and a target that drops it MUST fail
  validation
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_orca_exactly_once_requires_keyed_public_stream_tables

#### Scenario: HA stream table writes are at least once and deduplicated by key

- GIVEN a writer appends to an HA stream table
- WHEN the write repeats, because HA stream table writes are not transactional
- THEN the consumer MUST deduplicate by the key columns
- AND the target contract MUST state that HA stream table writes are at-least-once and rely on
  key-column deduplication
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_ha_stream_table_writes_rely_on_key_deduplication

#### Scenario: upstream changes enter by CDC source

- GIVEN an upstream database, the lake or an API source has changes to capture
- WHEN the target contract declares the CDC ingress for that source
- THEN MySQL MUST enter through `subscribeBinlog` into a PKEY current state and a separate
  append-only change table
- AND PostgreSQL and Oracle MUST enter through Debezium and Kafka into PKEY
- AND changes inside the lake MUST come from `table_changes` with persistent cursors
- AND files, object storage and APIs MUST enter through Duckle at-least-once
- AND the target MUST fail validation when a source names another mechanism
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_the_cdc_ingress_names_the_mechanism_for_each_source,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_a_cdc_source_with_another_mechanism_is_reported

### Requirement: Lakehouse Export Of Closed Trading Days

The data platform MUST export each closed trading-day partition of a DolphinDB table to DuckLake
with a lake-side exporter that pulls it by Arrow through the DolphinDB Python API, converts it to
the lake encoding, and commits the data rows and the manifest row, with a high-water mark and a
fingerprint, in one DuckLake transaction. The export MUST follow the recorded DuckLake write
discipline, MUST be idempotent and append-only for new rows, and MUST refuse a changed or removed
exported row.

#### Scenario: the DolphinDB source table matches its declaration

- GIVEN a DolphinDB table is declared as an exported lake table
- WHEN the exporter opens the source
- THEN it MUST report the DolphinDB engine and version
- AND a table that does not match the declaration MUST be refused
- AND a source decimal scale wider than the declared scale MUST be refused
- Acceptance:
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_the_engine_and_version_are_reported,
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_a_table_that_does_not_match_the_declaration_is_refused,
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_a_source_scale_wider_than_the_declared_scale_is_refused

#### Scenario: a closed trading day exports its first revision in one transaction

- GIVEN a DolphinDB table holds the rows of a closed trading day
- WHEN the exporter exports that day
- THEN it MUST pull the partition by Arrow and convert it with the lake encoding: exchange-local
  naive source timestamps MUST become timezone-aware instants in the dataset time zone, and
  decimals MUST be cast to the declared lake precision and scale
- AND it MUST write the data rows and the manifest row, which hold the day's high-water mark and
  fingerprint, in one DuckLake transaction
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_a_first_export_writes_rows_and_manifest_in_one_transaction,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_each_days_rows_and_manifest_row_share_one_transaction,
  tests/unit/di_effect_data/io/storage/lakehouse/test_encoding.py::test_the_source_rows_convert_to_the_lake_types_and_stamp_alike,
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_each_exported_day_commits_its_data_and_manifest_in_one_snapshot

#### Scenario: the encoding converts both ways and refuses an ambiguous order

- GIVEN rows of the warehouse types or of the lake types
- WHEN the encoding converts them and stamps them
- THEN the source rows MUST convert to the lake types and stamp alike
- AND the lake rows MUST convert back to the warehouse types, with instants as exchange-local
  naive timestamps and DECIMAL128 carried as strings and cast with `decimal128(s, scale)` in
  DolphinDB
- AND a duplicate order key MUST be refused
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_encoding.py::test_the_source_rows_convert_to_the_lake_types_and_stamp_alike,
  tests/unit/di_effect_data/io/storage/lakehouse/test_encoding.py::test_the_lake_rows_convert_to_the_warehouse_types_and_back,
  tests/unit/di_effect_data/io/storage/lakehouse/test_encoding.py::test_the_duckdb_stamp_agrees_with_the_reference_encoding,
  tests/unit/di_effect_data/io/storage/lakehouse/test_encoding.py::test_a_duplicate_order_key_is_refused

#### Scenario: a repeat export writes nothing and new rows append a revision

- GIVEN a closed trading day was exported
- WHEN the exporter runs again for the same day
- THEN an unchanged day MUST write nothing
- AND rows added to the closed partition under new order keys MUST be appended as a new revision
- AND the export MUST issue only append and create statements
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_a_repeat_export_writes_nothing,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_rows_added_to_a_closed_partition_are_appended_as_a_revision,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_only_append_and_create_statements_are_issued,
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_a_repeat_export_writes_nothing_and_a_new_row_appends_a_revision

#### Scenario: a changed or removed exported row is refused

- GIVEN a closed trading day was exported
- WHEN a row that was exported is changed or removed in the source
- THEN the export MUST be refused and MUST write nothing
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_a_changed_exported_row_is_refused_and_nothing_is_written,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_a_removed_exported_row_is_refused,
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_a_changed_exported_row_is_refused_and_the_catalog_is_unchanged

#### Scenario: a day outside the export contract is refused

- GIVEN a day proposed for export
- WHEN the day holds no rows, rows outside the day, a null order value or a duplicate order key
- THEN the export MUST be refused
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_a_day_with_no_rows_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_rows_outside_the_day_are_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_a_null_order_value_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_a_duplicate_order_in_the_source_is_refused

#### Scenario: the export applies the DuckLake write discipline

- GIVEN an exported lake table
- WHEN the exporter configures its catalog and writes its partitions
- THEN data inlining MUST be off on the exported table and snapshot expiry MUST be long and global
- AND the table MUST be partitioned by trading day and the catalog options MUST be set once
- AND the write discipline MUST be idempotent
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_the_export_sets_the_catalog_options_and_partitions_the_table_once,
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_the_write_discipline_is_idempotent,
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_the_write_discipline_options_and_partitioning_hold

### Requirement: Warm Back From The Lake

The data platform MUST warm a day back from the lake to a warehouse target only when the day's
high-water mark or fingerprint differs from the target's recorded mark, MUST load the day from a
pinned snapshot, MUST verify that the read-back stamps as the manifest says before recording the
mark, and MUST NOT write to the lake.

#### Scenario: an unmarked day is loaded, verified and recorded

- GIVEN the lake holds a manifest revision for a day past `through`
- WHEN the target holds no mark for that day
- THEN the day MUST be loaded, the read-back MUST be verified, and the mark MUST be recorded
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_warmback.py::test_a_day_without_a_mark_is_loaded_and_recorded,
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_load_replaces_the_day_and_returns_the_converted_readback,
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_record_appends_the_next_ledger_revision

#### Scenario: a matching mark and fingerprint skip the day

- GIVEN the target's mark holds the latest revision's high-water mark and fingerprint
- WHEN the warm-back runs again
- THEN the day MUST be skipped
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_warmback.py::test_a_matching_mark_and_fingerprint_skip_the_day

#### Scenario: a read-back that stamps differently is refused and not recorded

- GIVEN the rows read back from the lake
- WHEN the read-back stamps differently from the manifest's stamp
- THEN the warm-back MUST be refused and the mark MUST NOT be recorded
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_warmback.py::test_a_read_back_that_stamps_differently_is_refused_and_not_recorded

#### Scenario: a crash before the mark reloads the old day

- GIVEN a warm-back loaded a day and crashed before recording its mark
- WHEN the warm-back runs again
- THEN the old mark MUST remain and the next run MUST reload the day
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_warmback.py::test_a_crash_before_the_mark_leaves_the_old_mark_and_the_next_run_reloads

#### Scenario: a pinned snapshot pins the manifest and the rows

- GIVEN the warm-back runs at a pinned snapshot
- WHEN it reads the manifest and the rows
- THEN both MUST be read at that snapshot
- AND a revision that keeps the mark MUST be loaded for its new fingerprint
- AND days after `through` MUST NOT be warmed back
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_warmback.py::test_a_pinned_snapshot_pins_the_manifest_and_the_rows,
  tests/unit/di_effect_data/io/storage/lakehouse/test_warmback.py::test_a_revision_that_keeps_the_mark_is_loaded_for_its_new_fingerprint,
  tests/unit/di_effect_data/io/storage/lakehouse/test_warmback.py::test_days_after_through_are_not_warmed_back,
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_warm_back_from_a_pinned_snapshot_loads_once_and_skips_on_repeat

#### Scenario: a holder without a multi-table transaction keeps its own mark ledger

- GIVEN the warm-back target is an OLAP holder without a multi-table transaction
- WHEN the warm-back loads a day
- THEN it MUST upload the day as an Arrow IPC stream and replace the day's partition
- AND it MUST keep the marks in its own ledger, created once per target, and MUST send no delete
  when the conversion fails
- Acceptance:
  tests/unit/di_effect_data/io/connectors/database/test_clickhouse_lakehouse.py::test_the_ledger_is_created_once_per_target,
  tests/unit/di_effect_data/io/connectors/database/test_clickhouse_lakehouse.py::test_loaded_reads_the_mark_and_fingerprint_of_the_day,
  tests/unit/di_effect_data/io/connectors/database/test_clickhouse_lakehouse.py::test_load_replaces_the_day_and_reads_it_back,
  tests/unit/di_effect_data/io/connectors/database/test_clickhouse_lakehouse.py::test_a_failed_conversion_sends_no_delete,
  tests/unit/di_effect_data/io/connectors/database/test_clickhouse_lakehouse.py::test_the_insert_body_is_an_arrow_stream_serialized_by_pyarrow
