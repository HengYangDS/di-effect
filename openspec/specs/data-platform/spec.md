# data-platform Specification

## Purpose

Data-platform behaviour of the `di-effect-data`, `di-effect-adapters` and `di-effect-governance`
packages: point-in-time recovery, multi-source fusion, quant profile planning and data-quality
checks. Target engines, provider execution, metadata portals and schedulers stay optional
integrations outside this capability.

---

## Requirements

### Requirement: REQ-PIT-001

The platform MUST support point-in-time recovery from an immutable claims table and an as-of-k
derived view. Each claim MUST record its valid time and its knowledge time separately; a read at a
knowledge cutoff MUST return the state known at that cutoff; a late event MUST append a claim
without rewriting a published row or inverting an interval; and merging a stream at once MUST
equal applying it in batches.

#### Scenario: recover-point-in-time

- **WHEN** a series of CDC events are recorded in the chronicle.
- **THEN** the platform MUST be able to recover the state of any dataset at a specific PIT.
- **AND** the recovered state MUST match the expected state at that timestamp.
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_zipper.py::test_the_state_at_a_timestamp_is_recovered_from_the_zipper

#### Scenario: an earlier knowledge cutoff reads the old state

- GIVEN claims recorded with knowledge times
- WHEN the view is read at an earlier knowledge cutoff
- THEN the read MUST return the state known at that cutoff
- AND a claim whose knowledge time is later than the cutoff MUST NOT appear in the read
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_read_at_an_earlier_knowledge_cutoff_returns_the_old_state,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_an_earlier_cutoff_excludes_a_later_known_claim

#### Scenario: a late event appends a claim and never inverts an interval

- GIVEN a published zipper state
- WHEN a late event whose valid time precedes the current start is applied
- THEN it MUST append an immutable claim and MUST NOT rewrite a published row
- AND the view at a later knowledge cutoff MUST show the late claim only in its own valid interval
- AND every interval of the view MUST stay half-open and ascending
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_late_event_appends_a_claim_and_never_inverts_an_interval,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_late_event_changes_only_the_read_at_a_later_cutoff

#### Scenario: merge and apply share one derivation

- GIVEN a stream of CDC events
- WHEN it is merged at once or applied to the view in batches
- THEN both paths MUST return the same zipper rows
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_merge_equals_apply,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_merge_equals_apply_with_a_late_event

### Requirement: Generic Multi-Source Fusion

Multi-source CDC fusion MUST support an arbitrary number of input sources. It MUST stamp each
fused event with the caller's arrival time, MUST refuse a batch without one, and MUST resolve an
equal timestamp by the declared source priority, the first source first, never by arrival order.

#### Scenario: Generic Source Fusion Verification

- GIVEN three distinct row sets (RDBMS, CSV, API)
- WHEN `build_fused_cdc_payload` is called
- THEN the resulting payload MUST include events from all three sources correctly merged by
  timestamp
- Acceptance:
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_fused_cdc_orders_three_sources_without_mutating_rows

#### Scenario: an equal timestamp follows the declared source priority

- GIVEN two sources report the same key at the same timestamp with different values
- WHEN the fusion merges them, whichever order the rows arrive
- THEN the first declared source MUST win
- AND the latest-source count MUST follow the same winner
- Acceptance:
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_merge_latest_rows_keeps_the_first_source_on_equal_timestamp,
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_fused_cdc_equal_timestamps_follow_declared_source_priority

#### Scenario: fused rows without an arrival time are refused

- GIVEN source rows and no arrival time for the fused batch
- WHEN the fusion builds the CDC payload
- THEN it MUST be refused rather than given a time derived from the source timestamp
- Acceptance:
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_fused_cdc_refuses_rows_without_ingest_time,
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_multi_source_cdc_refuses_a_missing_ingest_time

### Requirement: Quant Platform Capability Lowers Through Repo-Owned Semantics First

The quant platform capability rail MUST lower through repo-owned contracts, IR, pipeline specs,
compiled sources, and evidence before projecting into external tools, portals, schedulers, or
warehouse runtimes.

#### Scenario: vendor runtimes stay downstream

- GIVEN a quant data workflow is authored for ingestion, PIT, quality, lineage, metadata, serving,
  or publication
- WHEN the workflow is compiled or projected
- THEN repo-owned semantic artifacts MUST define the meaning before any vendor runtime or portal is
  treated as an owner
- AND external schedulers, metadata portals, warehouses, lineage tools, and dashboards MUST remain
  adapters, projections, execution shells, or evidence sinks
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation,
  tests/unit/examples/test_orchestration_projection_surfaces.py::test_orchestrator_docs_and_examples_precompile_before_projection

#### Scenario: current data/orchestration path is the first capability reference implementation

- GIVEN a new capability-pack design needs a concrete implementation pattern
- WHEN maintainers choose the first reference path
- THEN the existing `PipelineSpec`, pipeline/query IR, CAS envelope, compiled orchestration source,
  and adapter contract SHOULD be used before inventing a generic capability framework
- AND new capability abstractions MUST NOT bypass the existing data/orchestration gold path without
  a documented code and docs rationale
- Acceptance:
  tests/unit/examples/test_orchestration_projection_surfaces.py::test_orchestrator_docs_and_examples_precompile_before_projection,
  tests/unit/examples/test_orchestration_projection_surfaces.py::test_no_data_platform_surface_projects_uncompiled_specs,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_selects_primary_planes

#### Scenario: quant platform support is capability-pack support before vendor-platform support

- GIVEN a quant platform scenario needs ingestion, PIT construction, quality checks, lineage,
  serving, publication, or audit
- WHEN current-epoch support is described or implemented
- THEN the support claim MUST name the repo-owned capability pack, spec, IR, compiled source, proof,
  and evidence path first
- AND external engines, portals, schedulers, warehouses, and metadata systems MUST remain downstream
  projections until tracked adapters and proof lanes make them current-active support
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_the_target_boundary_names_repo_owned_evidence_first,
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_selects_primary_planes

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

### Requirement: External Compute Roles

The data platform MUST assign non-overlapping roles to Arrow, Polars, Ray, and Dask.

#### Scenario: arrow polars ray dask roles are not peers

- GIVEN maintainers define external compute or interchange boundaries
- WHEN they choose among Arrow, Polars, Ray, and Dask
- THEN Arrow MUST act as the interchange ABI
- AND Polars MUST act as the local external compute engine
- AND Ray MUST act as the optional distributed external Python compute plane
- AND Dask MUST remain compatibility-only rather than a new first-party center
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_selects_primary_planes,
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_requires_role_membrane_deletion_tests

### Requirement: Quant Target Topology Boundary Reports Contract-Only Support

The quant data-platform target topology MUST expose selected target roles, role membranes, deletion
tests, proof obligations, and unsupported execution claims as structured target evidence.

#### Scenario: target topology record preserves role membranes and deletion tests

- GIVEN the selected quant target architecture is read
- WHEN the post-LTS topology boundary payload is built
- THEN the payload MUST include the target architecture `support_claim`
- AND it MUST include role membrane ids and deletion-test coverage
- AND it MUST include evidence refs to the data-platform target architecture and relevant specs
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation,
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_the_target_boundary_names_repo_owned_evidence_first

#### Scenario: target contract is not target backend execution

- GIVEN the quant target topology boundary payload exists
- WHEN agents or tests inspect runtime claims
- THEN provider execution, provider persistence, network IO, Rust hot-path runtime, and target
  backend execution MUST remain unsupported
- AND target backend activation MUST require separate adapter implementation and proof evidence
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation,
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_invalid_target_contract

### Requirement: DolphinDB Scripts Receive Their Inputs By Name

A DolphinDB script that the adapter runs MUST receive a parameter mapping that is not empty as the
dictionary variable `params` and a sink's data as the table variable `data`, uploaded through the
client before the run and removed from the session after it. The adapter MUST NOT pass a mapping to
the client as a positional argument. A run whose script returns no value MUST be a successful run;
only a caller that needs a value MAY treat a missing one as an error.

#### Scenario: a script without a result succeeds

- GIVEN a DolphinDB script whose last statement assigns a variable or undefines one
- WHEN the adapter runs it
- THEN the run MUST succeed and return no value
- Acceptance:
  tests/unit/di_effect_adapters/database/dolphindb/test_script.py::test_a_script_without_a_result_is_a_successful_run,
  tests/services/heavy/test_dolphindb.py::test_a_script_without_a_result_succeeds

#### Scenario: a script reads its parameters by key

- GIVEN a parameter mapping that holds `ddb.target.table`
- WHEN the adapter runs a script with it
- THEN the script MUST read the value as `params["ddb.target.table"]`
- AND after the run the session MUST hold no variable `params`
- Acceptance:
  tests/unit/di_effect_adapters/database/dolphindb/test_script.py::test_parameters_are_uploaded_by_name_and_removed_after_the_run,
  tests/services/heavy/test_dolphindb.py::test_a_script_reads_its_parameters_by_name

#### Scenario: the sink hands its rows to the script

- GIVEN a DolphinDB sink with a client and a list of row mappings
- WHEN the sink writes
- THEN its script MUST receive the rows as the table `data`
- AND a read of the target table after the write MUST return those rows
- Acceptance:
  tests/unit/di_effect_adapters/database/dolphindb/test_script.py::test_row_mappings_are_uploaded_as_a_table,
  tests/services/heavy/test_dolphindb.py::test_the_sink_appends_its_rows_through_a_session

#### Scenario: a sink without rows runs no script

- GIVEN a DolphinDB sink with a client and an empty list of rows
- WHEN the sink writes
- THEN it MUST run no script and report zero rows written
- Acceptance:
  tests/unit/di_effect_data/io/connectors/registration/database/dolphindb/test_dolphindb_register.py::test_a_client_sink_without_rows_runs_no_script

#### Scenario: a source needs a value

- GIVEN a DolphinDB source whose script returns no value
- WHEN the source reads
- THEN the read MUST fail with an error that names the missing result
- Acceptance:
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb.py::test_a_source_without_a_result_fails_naming_the_missing_result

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

### Requirement: Data Quality Engines Stay Optional Behind Built-In Checks

The data platform MUST evaluate its built-in quality checks with no external quality engine
installed. External engines MUST remain optional integrations recorded in the quality integration
registry; documentation MUST describe them as optional unless an adapter makes one required.

#### Scenario: built-in checks run without an external engine

- GIVEN no external data-quality engine is installed
- WHEN built-in quality checks are evaluated against a dataset
- THEN the evaluation MUST return a report of each check's outcome
- Acceptance:
  tests/unit/di_effect_data/quality/test_builtin_checks.py::test_run_quality_checks_aggregates_builtins

#### Scenario: data-quality engines remain optional probes

- GIVEN documentation mentions Great Expectations or dbt
- WHEN it describes validation or quality evidence
- THEN it MUST describe those engines as optional integrations
- AND the built-in checks and their registry MUST remain the owner of data-quality meaning
- Acceptance:
  tests/unit/di_effect_data/quality/test_integration_registry.py::test_quality_optional_dependencies_are_derived_from_registry,
  tests/unit/di_effect_data/quality/test_integration_registry.py::test_quality_engine_surface_does_not_redeclare_engine_optional_facts,
  tests/unit/repository/test_data_platform_claims.py::test_quality_engines_are_described_as_optional

### Requirement: Kolmogorov-Smirnov Drift Compares Complete Empirical Distributions

The KS drift check MUST measure the largest gap between the empirical cumulative distributions of
the reference and current data, taken after all observations at each distinct value, so that tied
and repeated values count in full. It MUST pass when that distance is at most the threshold and fail
when it exceeds it, in either direction of comparison, and MUST refuse a non-positive threshold.

#### Scenario: equal distributions have no distance

- GIVEN reference and current data with the same proportions of each value, in any order or
  multiplicity, such as 1, 1, 2, 2 against 1, 2
- WHEN the KS drift check is evaluated with any positive threshold
- THEN the check MUST pass
- Acceptance:
  tests/unit/di_effect_data/quality/test_builtin_checks.py::test_drift_ks_compares_empirical_cdf_jumps

#### Scenario: a partial shift is measured at the complete jump

- GIVEN reference 1, 1, 2 and current 1, 2, 2
- WHEN the check is evaluated in either direction
- THEN it MUST pass with a threshold just above one third
- AND it MUST fail with a threshold just below one third
- Acceptance:
  tests/unit/di_effect_data/quality/test_builtin_checks.py::test_drift_ks_compares_empirical_cdf_jumps

#### Scenario: disjoint distributions are at distance one

- GIVEN reference 0, 0 and current 1, 1
- WHEN the check is evaluated with a threshold just below one
- THEN the check MUST fail
- Acceptance:
  tests/unit/di_effect_data/quality/test_builtin_checks.py::test_drift_ks_compares_empirical_cdf_jumps

#### Scenario: a non-positive threshold is refused

- GIVEN a threshold of zero
- WHEN the KS drift check is created
- THEN creation MUST fail with an error
- Acceptance:
  tests/unit/di_effect_data/quality/test_builtin_checks.py::test_drift_ks_validation_and_branches

### Requirement: Integration Facts Have One Owner Per Package

Each package that integrates optional third-party software MUST hold that software's identity,
requirement and capability facts in one registry of its own, and its optional-dependency probes MUST
read that registry. Connector types and their required fields MUST have one owner that I/O
specifications, metadata policy and connector registration all read.

#### Scenario: optional SDK facts stay package-local

- GIVEN an integration needs a package identity, requirement string, capability labels or extra name
- WHEN the integration belongs to data runtime, data quality, orchestration or governance
- THEN the owning package MUST expose exactly one registry for those facts
- AND a lookup of an unregistered integration MUST fail with an error naming it
- Acceptance:
  tests/unit/di_effect_data/quality/test_integration_registry.py::test_unknown_integration_is_refused_by_its_id,
  tests/unit/di_effect_data/quality/test_integration_registry.py::test_quality_optional_dependencies_are_derived_from_registry,
  tests/unit/di_effect_data/quality/test_integration_registry.py::test_quality_registry_is_pyproject_optional_dependency_authority,
  tests/unit/di_effect_data/quality/test_integration_registry.py::test_quality_engine_surface_does_not_redeclare_engine_optional_facts,
  tests/unit/di_effect_adapters/test_integration_registry.py::test_adapter_optional_dependencies_are_derived_from_registry,
  tests/unit/di_effect_adapters/test_integration_registry.py::test_adapter_registry_is_pyproject_optional_dependency_authority,
  tests/unit/di_effect_adapters/test_integration_registry.py::test_adapter_surfaces_do_not_redeclare_optional_dependency_facts,
  tests/unit/di_effect_orchestration/test_integration_registry.py::test_integration_optional_dependencies_are_derived_from_registry,
  tests/unit/di_effect_orchestration/test_integration_registry.py::test_integration_registry_is_pyproject_optional_dependency_authority,
  tests/unit/di_effect_orchestration/test_integration_registry.py::test_reactive_surface_does_not_redeclare_optional_dependency_facts,
  tests/unit/di_effect_governance/test_integration_registry.py::test_governance_optional_dependencies_are_derived_from_registry,
  tests/unit/di_effect_governance/test_integration_registry.py::test_governance_registry_is_pyproject_optional_dependency_authority

#### Scenario: connector policy semantics stay single-sourced

- GIVEN a source or sink connector type is supported by data-platform I/O
- WHEN required fields, metadata policy or connector registration are read
- THEN each MUST take the connector type and its field requirements from the one semantic owner
- AND object-store registration MUST register the connector kinds that owner lists
- Acceptance:
  tests/unit/di_effect_data/io/connectors/test_semantics.py::test_connector_field_requirements_are_mece,
  tests/unit/di_effect_data/io/connectors/test_semantics.py::test_connector_field_requirement_messages_are_canonical,
  tests/unit/di_effect_data/io/connectors/test_semantics.py::test_policy_registry_declares_connector_requirement_keys,
  tests/unit/di_effect_data/io/connectors/test_semantics.py::test_policy_registry_type_enums_follow_connector_semantics,
  tests/unit/di_effect_data/io/connectors/test_semantics.py::test_object_store_connector_kinds_are_canonical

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

### Requirement: CDC Time Layers

The data platform MUST keep valid time, row knowledge time and table snapshot time apart on every
CDC claim. An event MUST carry its arrival time; an optional provider time MUST carry a declared
basis and MUST NOT be filled with an invented value; the snapshot time MUST stay a read pin and
MUST NOT be a claim field.

#### Scenario: an event without an arrival time is refused

- GIVEN a CDC event that carries no arrival time
- WHEN it is normalized or merged
- THEN it MUST be refused rather than given the source time
- Acceptance:
  tests/unit/di_effect_data/cdc/events/test_normalize.py::test_an_event_without_an_arrival_time_is_refused,
  tests/unit/di_effect_data/cdc/events/test_normalize.py::test_normalize_cdc_event_errors

#### Scenario: a claim keeps valid time, arrival time and knowledge time apart

- GIVEN CDC events whose arrival time differs from their source time
- WHEN their claims and zipper rows are built
- THEN each claim MUST carry its valid time, its arrival time and its knowledge time as separate
  fields
- AND a claim without its own knowledge time MUST take the arrival time
- AND a zipper row MUST carry the valid interval from valid time and the knowledge time separately
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_claim_carries_valid_time_arrival_time_and_knowledge_time_apart,
  tests/unit/di_effect_data/cdc/events/test_normalize.py::test_known_from_defaults_to_the_arrival_time,
  tests/unit/di_effect_data/cdc/state/test_zipper.py::test_zipper_rows_carry_valid_time_and_knowledge_time_separately

#### Scenario: a provider time needs a declared basis

- GIVEN an event that states a provider time
- WHEN it has no basis or a basis outside the declared set
- THEN it MUST be refused
- AND an event without a provider time MUST keep none
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_provider_time_needs_a_declared_basis,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_provider_time_with_a_basis_is_recorded

### Requirement: Late Policy Governs Late Events

The platform MUST read `backfill.late_policy` from pipeline metadata and apply it to CDC events
behind the watermark: `drop` discards them, `reprocess` accepts them as claims and `quarantine`
sets them aside. An absent policy MUST reprocess, a value outside the three MUST be refused, and
an event at or after the watermark MUST always be accepted.

#### Scenario: a declared policy routes an event behind the watermark

- GIVEN pipeline metadata declaring drop, reprocess or quarantine
- WHEN a batch holds an event whose source time is before the watermark
- THEN the event MUST be routed to the list the policy names
- AND the event MUST be accepted as a claim only under reprocess
- Acceptance:
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_drops_events_before_the_watermark,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_reprocesses_events_before_the_watermark,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_quarantines_events_before_the_watermark

#### Scenario: the policy is read from metadata and defaults to reprocess

- GIVEN pipeline metadata with or without `backfill.late_policy`
- WHEN the policy is read
- THEN a declared drop, reprocess or quarantine MUST be returned
- AND an absent key MUST return reprocess
- AND any other value MUST be refused
- Acceptance:
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_read_late_policy_returns_the_declared_policy,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_read_late_policy_defaults_to_reprocess,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_read_late_policy_refuses_an_unknown_policy

#### Scenario: an event at or after the watermark is always accepted

- GIVEN a batch with an event whose source time equals or follows the watermark
- WHEN the late policy is applied
- THEN the event MUST be accepted under every policy
- Acceptance:
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_accepts_events_at_or_after_the_watermark

### Requirement: Dataset Contract

The platform MUST validate one versioned `DatasetContract` merging identity, fact shape, sources,
read modes, arbitration, comparison, coverage, completeness, revision, window, gate, quality,
retention and evidence. The mode MUST follow from `fact_kind` and `temporal_shape`; an event fact
without a row-level `as_of` read, a missing section, an unknown value or a gate that is not
fail-closed MUST be refused.

#### Scenario: a contract with every required section validates

- GIVEN a contract declaring every required section with valid values
- WHEN the contract is validated
- THEN the report MUST have no issue
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_a_complete_contract_validates

#### Scenario: a missing section or an unknown value is refused

- GIVEN a contract missing a required section, naming an unknown source kind or read mode, or
  declaring a gate that is not fail-closed
- WHEN the contract is validated
- THEN the report MUST name the refused section or value
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_a_missing_section,
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_an_unknown_source_kind_and_read_mode,
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_a_gate_that_is_not_fail_closed

#### Scenario: an event contract needs a row-level as_of read

- GIVEN a contract whose `fact_kind` is event
- WHEN the contract declares no `as_of` read mode marked row-level
- THEN the contract MUST be refused
- AND the same contract with a row-level `as_of` read MUST validate
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_event_contract_without_row_level_as_of_is_refused,
  tests/unit/di_effect_data/contract/test_dataset.py::test_event_contract_with_row_level_as_of_validates

#### Scenario: the fact mode follows fact_kind and temporal_shape

- GIVEN a contract's `fact_kind` and `temporal_shape`
- WHEN the mode is derived
- THEN event MUST be append, state with point MUST be revision or document for an object
  reference, and attribute with interval MUST be interval
- AND a state with interval or an attribute with point MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_mode_follows_fact_kind_and_temporal_shape,
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_mode_refuses_an_unsupported_pair

### Requirement: Domain Reference Objects

The platform MUST model instrument, alias, issuer, trading calendar and session, data source and
licence. An alias MUST carry a supplier validity interval and a knowledge time and resolve at the
read's validity and knowledge time. Licence combination MUST union prohibitions, intersect allowed
purposes and regions, take the smallest retention and the least upper bound classification, and
refuse an empty intersection or a co-location conflict.

#### Scenario: an alias resolves at its validity time and its knowledge time

- GIVEN aliases with a supplier validity interval and a knowledge time
- WHEN an alias is resolved at a valid time and a knowledge time
- THEN it MUST return the instrument of the alias known at that knowledge time and valid at that
  valid time
- AND an alias learned after the cutoff MUST NOT be seen at the earlier cutoff
- Acceptance:
  tests/unit/di_effect_data/domain/test_instrument.py::test_resolve_alias_returns_the_instrument_valid_at_the_time,
  tests/unit/di_effect_data/domain/test_instrument.py::test_a_later_known_alias_changes_only_the_later_read,
  tests/unit/di_effect_data/domain/test_instrument.py::test_records_refuse_empty_identity_text

#### Scenario: licence combination follows the per-key algebra

- GIVEN two sources with licences
- WHEN the licences are combined
- THEN forbidden terms MUST be the union, allowed purposes and regions MUST be the intersection,
  retention MUST be the smallest bound and classification MUST be the least upper bound
- Acceptance:
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_unions_prohibitions_and_intersects_purposes,
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_takes_the_minimum_retention_and_the_join_classification

#### Scenario: an empty intersection or a co-location conflict is refused

- GIVEN licences with no shared allowed purpose, no shared region, or a co-location ban naming
  another source in the combination
- WHEN the licences are combined
- THEN the combination MUST be refused
- Acceptance:
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_refuses_an_empty_purpose_intersection,
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_refuses_an_empty_region_intersection,
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_refuses_a_colocation_conflict

#### Scenario: the trading calendar answers its days and sessions

- GIVEN a trading calendar with its timezone, trading days and sessions
- WHEN a day is asked for its trading state and sessions
- THEN a declared trading day MUST answer true with its sessions and another day MUST answer false
- AND an unknown timezone or a session closing before it opens MUST be refused
- Acceptance:
  tests/unit/di_effect_data/domain/test_calendar.py::test_calendar_answers_trading_days_and_sessions,
  tests/unit/di_effect_data/domain/test_calendar.py::test_calendar_refuses_an_unknown_timezone_or_bad_session

### Requirement: Claims And Corrections

The platform MUST keep vendor, derived and correction rows in one claims table. A correction MUST
target one claim or key, carry a submitter, a distinct approver, reason, evidence reference, before
and after digests, an idempotent key and a binding, and take its knowledge time at publication,
which a submitter MUST NOT set or backdate. Its content type MUST follow its rule; two corrections
resolving to one row MUST conflict; a version-bound correction MUST expire with an evidence row.

#### Scenario: a correction is a claim of its source with a publication time

- GIVEN a correction record
- WHEN the correction is built
- THEN it MUST keep the source identity and carry submitter, approver, reason, evidence
  reference, before and after digests and the idempotent key
- AND a record carrying `known_from`, a publication time before ingestion, an approver equal to
  the submitter or an after digest that is not its payload's MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_keeps_the_source_identity_and_carries_provenance,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_cannot_set_known_from_or_backdate_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_refuses_a_self_approval,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_declared_digest_that_is_not_the_payloads_is_refused

#### Scenario: each correction content type follows its rule

- GIVEN a source's claims and a correction of each content type
- WHEN the corrected source view is derived at a knowledge cutoff
- THEN append MUST add a missing version, be a no-op for an identical version and be refused for
  a different one
- AND overwrite MUST replace an existing target and may write null
- AND delete MUST mask a matching target without rewriting it and be a no-op on a missing target
- AND ignore MUST have no effect
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_append_adds_a_missing_version_and_is_idempotent,
  tests/unit/di_effect_data/contract/test_claims.py::test_append_refuses_a_different_version,
  tests/unit/di_effect_data/contract/test_claims.py::test_overwrite_replaces_the_target_and_may_write_null,
  tests/unit/di_effect_data/contract/test_claims.py::test_overwrite_refuses_a_missing_target,
  tests/unit/di_effect_data/contract/test_claims.py::test_delete_masks_the_target_without_rewriting_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_delete_on_a_missing_target_is_a_noop,
  tests/unit/di_effect_data/contract/test_claims.py::test_ignore_has_no_effect

#### Scenario: two corrections resolving to one row are an unresolved conflict

- GIVEN two effective corrections that resolve to one row at a knowledge cutoff
- WHEN the corrected source view is derived
- THEN the view MUST report the row as an unresolved conflict and MUST NOT apply either
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_two_effective_corrections_on_one_target_conflict,
  tests/unit/di_effect_data/contract/test_claims.py::test_identical_content_corrections_on_one_target_conflict,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_claim_bound_and_a_key_bound_correction_on_one_row_conflict

#### Scenario: a version-bound correction expires with an evidence row

- GIVEN a version-bound correction and a newer version of its target's key published later
- WHEN the corrected source view is derived at a cutoff after the newer version
- THEN the correction MUST NOT apply and an expiry evidence row MUST name the target, the
  correction and the newer version
- AND a key-bound correction MUST reach only the version at its own publication cut
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_a_version_bound_correction_expires_with_a_newer_version,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_key_bound_correction_does_not_reach_a_newer_version

### Requirement: Verdicts And Evidence

The platform MUST record a verdict row for every published value, naming the winning source, rule
version, input digest, evidence reference, knowledge time and the verdict it supersedes. A
correction MUST keep the source identity as provenance, and an earlier knowledge cutoff MUST read
the earlier value and the earlier verdict.

#### Scenario: an earlier cutoff reads the old value and the old verdict

- GIVEN a correction published at a later knowledge time and a verdict that supersedes an earlier
  verdict
- WHEN the corrected view and the verdicts are read at the earlier cutoff
- THEN the old value MUST be returned without the later correction
- AND the earlier verdict MUST be returned and MUST name the verdict it supersedes
- AND a revocation MUST cancel its correction only from the revocation's knowledge time
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_an_earlier_cutoff_reads_the_old_value,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_verdict_supersedes_the_earlier_verdict_and_old_k_still_reads_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_revocation_cancels_a_correction_from_its_knowledge_time

### Requirement: Two-Source Compare And Gate

The platform MUST compare two sources' corrected views at one knowledge cutoff by the contract's
field comparators and write difference rows with digests and magnitudes only. A difference, an
unresolved correction conflict, a missing source or an issue MUST block the gate; a pending
correction MUST hold it at unknown; a correction rerun at a later cutoff MUST pass when the views
agree; and an earlier cutoff MUST read the old difference and gate.

#### Scenario: two sources are compared at one knowledge cutoff

- GIVEN two sources' corrected views at one knowledge cutoff and a contract's field comparators
- WHEN the sources are compared
- THEN an equal key MUST produce no difference and a differing key MUST produce one difference row
  per differing field with the digest and the magnitude only
- AND a missing key MUST produce a missing difference row
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_two_sources_are_compared_at_one_knowledge_cutoff,
  tests/unit/di_effect_data/contract/test_compare.py::test_difference_rows_keep_digests_and_magnitudes_only,
  tests/unit/di_effect_data/contract/test_compare.py::test_decimal_threshold_and_null_semantics

#### Scenario: a conflict blocks the gate

- GIVEN a difference above the field threshold, an unresolved correction conflict or a source
  with no rows at the cutoff
- WHEN the compare runs
- THEN the gate MUST be block or unknown and MUST NOT be pass
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_a_difference_blocks_the_gate,
  tests/unit/di_effect_data/contract/test_compare.py::test_an_unresolved_correction_conflict_blocks_the_gate,
  tests/unit/di_effect_data/contract/test_compare.py::test_a_missing_source_blocks_the_gate

#### Scenario: a pending correction holds the gate at unknown

- GIVEN a pending correction naming a key in the partition and no difference
- WHEN the compare runs
- THEN the gate MUST be unknown
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_a_pending_correction_holds_the_gate_at_unknown

#### Scenario: a correction rerun passes

- GIVEN a blocked compare and a correction published at a later cutoff that makes the corrected
  views agree
- WHEN the compare is rerun at the later cutoff
- THEN the gate MUST be pass and a verdict row MUST name the winning source, the rule version,
  the input digest, the evidence reference and the verdict it supersedes
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_a_correction_rerun_passes,
  tests/unit/di_effect_data/contract/test_compare.py::test_the_daily_two_source_example_blocks_corrects_and_reruns

#### Scenario: an earlier cutoff reads the old difference and gate

- GIVEN a compare that blocked at an earlier cutoff and passed after a correction
- WHEN the compare is read at the earlier cutoff again
- THEN the old difference and the block MUST be returned
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_an_earlier_cutoff_reads_the_old_difference_and_gate

### Requirement: Policy list compiles to native grants

The kit MUST model the four principal kinds (person, workload run, service account, agent), the
one team each principal belongs to, and a declarative policy list (subject, team, actions,
resource, conditions, obligations). `compile_grants` MUST project the same grants, each carrying
its team, to every native owner, with no runtime general decision point. An agent MUST carry its
subject and actor; an unknown action, condition, principal kind, a missing team or a repeated
rule id MUST be refused.

#### Scenario: Every native owner gets the same grants as the policy list

- GIVEN a policy list with a reader rule and a writer rule for one team
- WHEN grants are compiled
- THEN every native owner MUST receive the same grant set as the list and every grant MUST carry
  the rule's team
- Acceptance:
  tests/unit/di_effect_governance/test_policy_declaration.py::test_every_native_owner_gets_the_same_grants_as_the_policy_list,
  tests/unit/di_effect_governance/test_policy_declaration.py::test_every_native_owner_gets_the_same_team_scoped_grants_as_the_policy_list

#### Scenario: An agent principal and invalid policy declarations are refused

- GIVEN an agent, the other principal kinds, and invalid rules
- WHEN they are built
- THEN an agent MUST carry distinct subject and actor, a principal and a rule without a team MUST
  be refused, and invalid rules MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_principals.py::test_an_agent_principal_carries_its_subject_and_actor,
  tests/unit/di_effect_governance/test_principals.py::test_the_four_principal_kinds_validate_their_fields,
  tests/unit/di_effect_governance/test_principals.py::test_a_principal_requires_a_team,
  tests/unit/di_effect_governance/test_policy_declaration.py::test_the_policy_list_refuses_invalid_rules,
  tests/unit/di_effect_governance/test_policy_declaration.py::test_a_rule_requires_a_team_and_grants_carry_it

### Requirement: The gateway refuses direct bucket reads

The agent read gateway MUST show a principal only the candidate tables its policy allows for the
purpose and the principal's team, MUST admit a read of an allowed table with its read mode and the
policy version, MUST refuse any other read including a table allowed only to another team, and
MUST refuse a direct bucket or file path read.

#### Scenario: A reader sees only allowed tables

- GIVEN a policy list allowing one agent two tables for research
- WHEN the gateway lists visible tables or reads a table
- THEN only allowed tables and purposes MUST be admitted and the rest refused
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_reader_sees_only_allowed_tables,
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_gateway_read_admits_allowed_tables_and_refuses_others

#### Scenario: A principal never sees another team's table

- GIVEN rules of two teams naming the same subject and allowing different tables
- WHEN a principal of one team lists visible tables or reads the other team's table
- THEN only its own team's tables MUST be admitted and the other team's table MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_principal_never_sees_another_teams_table

#### Scenario: A direct bucket read is refused

- GIVEN a principal making a read with a direct object-storage URI or the direct path helper
- WHEN the gateway admits the read
- THEN it MUST refuse with access denied
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_a_direct_bucket_read_is_refused

### Requirement: The controlled writer is prefix-only

The controlled writer MUST admit a write only from its service account under its declared prefix.
A write from any other principal or to a path outside the prefix MUST be refused.

#### Scenario: An over-reaching write is refused

- GIVEN a controlled writer for one catalog, its service account, an agent and two targets
- WHEN a write is admitted
- THEN the in-prefix write MUST be admitted and the outside-prefix write and the agent write
  MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_read_gateway.py::test_an_over_reaching_write_is_refused_and_the_writer_is_prefix_only

### Requirement: The audit record carries minimal identity, purpose, policy version, read mode and pins

The audit record MUST be a closed record carrying subject, team, actor, purpose, policy version
and the input pin vector plus the minimal identity, binding and decision fields. A read mode
belongs to a read record: it MUST be a read mode when present, required when the action is
`read` and absent otherwise. The record MUST have no free-form payload, and filters MUST find
records by each minimal field, the team and the pin vector.

#### Scenario: An audit record carries identity, purpose, policy version, read mode and pins

- GIVEN an admitted read with a pin vector
- WHEN the audit record is built and filtered
- THEN it MUST carry the minimal fields including the team and be found by each filter
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_carries_identity_purpose_policy_version_read_mode_and_pins,
  tests/unit/di_effect_governance/test_audit_records.py::test_audit_filters_find_records_by_each_minimal_field_and_pin_vector,
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_carries_the_team

#### Scenario: A read mode belongs to a read record

- GIVEN a record whose action is `read` without a read mode, a read record with an invalid
  mode and a write record without a mode
- WHEN the record is built
- THEN the first two MUST be refused and the write record MUST be accepted without a mode
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_a_read_mode_belongs_to_a_read_record

#### Scenario: A closed audit record refuses invalid values

- GIVEN an unknown decision, read mode or an extra field
- WHEN the record is built
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_audit_records.py::test_an_audit_record_refuses_invalid_values_and_has_no_open_payload

### Requirement: Cross-Table Falsification Vetoes The Compare

A cross-table falsification finding that names a key present on either side's view MUST veto the
compare, block the gate and derive no value. A finding for another key MUST NOT block, and a
finding without a key MUST be refused.

#### Scenario: a cross-table falsification vetoes the gate and derives nothing

- GIVEN a compare that would pass and a falsification finding naming a key in its partition
- WHEN the compare runs with the finding
- THEN the gate MUST be block with reason `falsified`, the finding MUST be reported, and no
  difference row and no verdict MUST be produced
- AND a finding naming a key outside the partition MUST leave the gate at pass
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_cross_table_falsification_vetoes_the_gate_and_derives_nothing,
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_falsification_for_another_partition_does_not_block

#### Scenario: a falsification finding must name a key

- GIVEN a falsification finding with no `pk`
- WHEN the compare runs
- THEN it MUST refuse the finding with `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_falsification_finding_without_a_key_is_refused

### Requirement: The Flip Guard Compares Against The Last Published Verdict

A passing compare whose verdict would change a key's winner relative to the last published verdict
MUST block with reason `flip`, unless `gate.flip_threshold` allows that many flips or a named
release covers them. A change set larger than `gate.large_batch_threshold` MUST block with reason
`release_required` without a named release. A vendor observation that arrived after that verdict
and won by priority under the same rule version MUST NOT be a flip.

#### Scenario: a flip against the last published verdict blocks

- GIVEN a passing compare, a contract with no flip threshold, and a last published verdict that named another winner for a key
- WHEN the compare runs with that previous verdict and the new winner is not a later vendor observation
- THEN the gate MUST be block with reason `flip`, no verdict MUST be published and the flipped key MUST be reported
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_flip_against_the_last_published_verdict_blocks

#### Scenario: a later vendor observation is not a flip

- GIVEN a passing compare whose new winner is a vendor claim that arrived after the last published verdict, under the same rule version
- WHEN the compare runs with that previous verdict
- THEN the gate MUST be pass and the verdicts MUST be published
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_later_vendor_observation_is_not_a_flip

#### Scenario: an unchanged winner is not a flip

- GIVEN a passing compare and a last published verdict naming the same winner
- WHEN the compare runs with that previous verdict
- THEN the gate MUST be pass and the verdicts MUST be published
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_an_unchanged_winner_is_not_a_flip

#### Scenario: a flip within the contract's threshold publishes

- GIVEN a contract whose `gate.flip_threshold` is 1 and a passing compare with one flipped key
- WHEN the compare runs with the last published verdict
- THEN the gate MUST be pass, the verdicts MUST be published and the flip MUST be reported
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_a_flip_within_the_contract_threshold_publishes

#### Scenario: a change set above the large-batch threshold needs a release

- GIVEN a contract whose `gate.large_batch_threshold` is 1 and a passing compare whose change set is larger, with flips within `flip_threshold`
- WHEN the compare runs without a release
- THEN the gate MUST be block with reason `release_required` and no verdict MUST be published
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_an_oversized_change_set_needs_a_named_release

#### Scenario: a named release publishes past the thresholds

- GIVEN a passing compare that exceeds `flip_threshold` or `large_batch_threshold`
- WHEN the compare runs with a named release naming its id, approver and release time
- THEN the gate MUST be pass, the verdicts MUST be published, the flips MUST be reported and the release MUST be reported on the result
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_a_named_release_publishes_past_the_thresholds

#### Scenario: an incomplete release is refused

- GIVEN a named release missing its id, approver or release time, or naming it empty
- WHEN the compare runs with that release
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_an_incomplete_release_is_refused

#### Scenario: the contract refuses an invalid gate threshold

- GIVEN a contract whose `gate.flip_threshold` or `gate.large_batch_threshold` is negative, a boolean or not an integer
- WHEN the contract is validated
- THEN the report MUST name the refused value
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_an_invalid_gate_threshold

#### Scenario: a rule change is a flip even when the vendors deliver again

- GIVEN a published verdict, a new rule naming another winner, and both vendors' rows delivered again after that verdict
- WHEN the compare runs at the new cutoff without a release
- THEN the gate MUST be block with reason `flip`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_rule_change_flips_even_when_the_vendors_deliver_again

### Requirement: Coverage Is Classified Three Ways

The compare MUST classify each key of the partition against the registered coverage: a key
present on either side's view is covered when registered and has no coverage otherwise; a
registered key with no row is a registered no-event record or abnormal missing. Abnormal missing
MUST block the gate at once; no coverage and no event MUST hold it at unknown. A coverage that is
not a mapping of registered keys or names a key it cannot use MUST be refused.

#### Scenario: a covered partition passes

- GIVEN a passing compare whose keys the registered coverage names and both views carry
- WHEN the compare runs with the coverage
- THEN the gate MUST be pass and the coverage findings MUST be empty
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_covered_partition_passes

#### Scenario: a key with no coverage holds the gate at unknown

- GIVEN a compare whose views carry a key the registered coverage does not name
- WHEN the compare runs with the coverage
- THEN the gate MUST be unknown with reason `no_coverage` and the key MUST be reported as
  `no_coverage`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_key_with_no_coverage_holds_the_gate_at_unknown

#### Scenario: a registered no-event key holds the gate at unknown

- GIVEN a registered key with a no-event record and no row on either side
- WHEN the compare runs with the coverage
- THEN the gate MUST be unknown with reason `no_event` and the key MUST be reported as `no_event`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_registered_no_event_key_holds_the_gate_at_unknown

#### Scenario: an expected key with no row is abnormal missing

- GIVEN a registered key with no row on either side and no no-event record
- WHEN the compare runs with the coverage
- THEN the gate MUST be block with reason `abnormal_missing` and the key MUST be reported as
  `abnormal_missing`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_an_expected_key_with_no_row_is_abnormal_missing

#### Scenario: a registered key on one side only is covered

- GIVEN a registered key present on one side's view only, or a key whose rows are masked
- WHEN the compare runs with the coverage
- THEN the key MUST be covered and MUST NOT be reported as a coverage finding
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_registered_key_on_one_side_only_is_covered,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_masked_key_is_still_covered

#### Scenario: a malformed coverage is refused

- GIVEN a coverage that is not a mapping, a key that is not non-empty text, an unknown key, or
  a no-event key that is not registered
- WHEN the compare runs with it
- THEN a non-mapping or non-iterable coverage MUST be refused with `TypeError` and the rest with
  `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_malformed_coverage_is_refused

### Requirement: The Lag Window Bounds The Two Sides' Knowledge Cutoffs

When the contract declares `window.lag_window`, a duration of a positive integer and a unit
`s`, `m`, `h`, `d` or `w`, the compare MUST read each side's knowledge cutoff as the latest
`known_from` among that side's claims at the cutoff, corrections included, and MUST block the
gate with reason `lag_window` when the two cutoffs differ by more than the window. The contract
validation MUST refuse a lag window that is not such a duration.

#### Scenario: a lag within the window passes

- GIVEN a passing compare whose two sides' latest knowledge differs by no more than the window
- WHEN the compare runs
- THEN the gate MUST be pass and the lag window report MUST say the window held
- AND a lag equal to the window MUST pass
- AND a side with no rows MUST skip the check
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_lag_within_the_window_passes,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_lag_equal_to_the_window_passes,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_missing_side_skips_the_lag_window

#### Scenario: a correction advances a side's cutoff

- GIVEN a side whose only later knowledge is a correction published at a later cutoff
- WHEN the compare runs with the lag window
- THEN that side's cutoff MUST be the correction's `known_from`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_correction_advances_the_side_cutoff,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_masked_row_counts_toward_the_side_cutoff

#### Scenario: a lag beyond the window blocks

- GIVEN a compare whose two sides' latest knowledge differs by more than the window
- WHEN the compare runs
- THEN the gate MUST be block with reason `lag_window` and the report MUST name both cutoffs
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_lag_beyond_the_window_blocks

#### Scenario: an unreadable lag window is refused

- GIVEN a contract whose `window.lag_window` is not a duration
- WHEN the contract is validated or the compare runs
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_an_unreadable_lag_window_is_refused,
  tests/unit/di_effect_data/contract/test_dataset.py::test_an_unreadable_lag_window_is_reported

### Requirement: Arbitration Rules Follow The Knowledge Cutoff

The compare MUST apply the arbitration rule with the latest `known_from` at or before
`rules_as_of`, which defaults to the compare's cutoff and MUST NOT be later than it. A rule without
`known_from` is known from the start. When no rule is known, the gate MUST NOT pass. Rules that
share a `known_from` or a `rule_version` MUST be refused.

#### Scenario: an earlier cutoff replays the earlier rule

- GIVEN a contract whose second rule became known after an earlier cutoff and names another winner
- WHEN the compare runs at the earlier cutoff and at the later one
- THEN the earlier run MUST give the first rule's winner and version, whatever the list order
- AND the later run MUST give the second rule's
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_an_earlier_cutoff_replays_the_earlier_rule,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_the_latest_known_rule_is_in_force

#### Scenario: a later cutoff can be replayed under older rules

- GIVEN a compare at a later cutoff and a `rules_as_of` before the second rule became known
- WHEN the compare runs
- THEN the first rule MUST be applied and the evidence MUST name `rules_as_of` and its version
- AND its evidence reference MUST differ from the run under the current rules
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_later_cutoff_replays_under_older_rules

#### Scenario: rules from after the cutoff are refused

- GIVEN a `rules_as_of` later than the compare's cutoff
- WHEN the compare runs
- THEN it MUST be refused with `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_rules_from_after_the_cutoff_are_refused

#### Scenario: a cutoff before the first rule is unknown

- GIVEN a contract whose only rule becomes known after the cutoff
- WHEN the compare runs
- THEN the gate MUST be unknown with reason `no_rule` and no verdict MUST be written
- AND a difference MUST still block
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_cutoff_before_the_first_rule_is_unknown,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_difference_outranks_a_missing_rule

#### Scenario: a rule change that flips a winner needs a release

- GIVEN a published verdict and a new rule that names another winner on unchanged data
- WHEN the compare runs at the new cutoff
- THEN the gate MUST be block with reason `flip`, and MUST pass when a named release covers it
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_rule_change_that_flips_a_winner_needs_a_release

#### Scenario: rules without an order are refused

- GIVEN two rules that share a `known_from`, two undated rules, a repeated `rule_version` or an
  unreadable `known_from`
- WHEN the contract is validated
- THEN each MUST be reported, and a compare over rules without an order MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_rules_without_an_order,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_compare_over_rules_without_an_order_is_refused

### Requirement: CDC Micro-Batch Advances Its Checkpoint And Watermark

A CDC micro-batch MUST run over the events of one batch with the previous checkpoint and watermark: the late policy MUST route events before the previous watermark, the watermark MUST advance to the batch's latest source time and MUST NOT move backwards, and the checkpoint MUST advance only to a later `(source_ts, source_seq)` position and MUST NOT move backwards. An empty batch MUST leave the checkpoint and the watermark unchanged, and an unknown late policy MUST be refused.

#### Scenario: the late policy routes a late event against the previous watermark

- GIVEN a previous watermark at 10:00 and a batch holding an event at 09:59 and one at 10:01
- WHEN the micro-batch runs under `drop`, `reprocess` or `quarantine`
- THEN the 09:59 event MUST be dropped, accepted or quarantined as the policy names, and the 10:01 event MUST be accepted under every policy
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_late_events_are_routed_against_the_previous_watermark

#### Scenario: an unknown late policy is refused

- GIVEN a policy outside `drop`, `reprocess` and `quarantine`
- WHEN the micro-batch runs, with or without events
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_an_unknown_policy_is_refused

#### Scenario: the watermark advances and never moves backwards

- GIVEN a previous watermark at 10:00
- WHEN a batch's latest source time is 10:05, or every event is before 10:00
- THEN the next watermark MUST be 10:05, or remain 10:00
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_the_watermark_advances_and_never_moves_backwards

#### Scenario: the checkpoint advances and never moves backwards

- GIVEN a checkpoint at `(10:00, 5)`
- WHEN a batch's last event is later than `(10:00, 5)`, or every event is at or before it
- THEN the next checkpoint MUST be the batch's last event, or remain the previous checkpoint
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_the_checkpoint_advances_and_never_moves_backwards

#### Scenario: an empty batch keeps the checkpoint and the watermark

- GIVEN a previous checkpoint and watermark
- WHEN the micro-batch runs with no events
- THEN the accepted, dropped and quarantined lists MUST be empty and the checkpoint and watermark MUST be the previous ones
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_an_empty_batch_keeps_the_checkpoint_and_watermark

### Requirement: Exported Warehouse Partitions Retire Only After Reconciliation

A warehouse partition past the service window MUST be reported retirable only when the lake export manifest holds a revision for its day, the warehouse partition's stamp equals the latest revision's stamp, and the lake rows still stamp as that revision. Every other held partition MUST be held with its reason: inside the window, not exported, changed in the warehouse, or disagreeing with the lake. A partition inside the window MUST be held as `in_window` whatever the manifest says.

#### Scenario: an exported partition past the window is retirable

- GIVEN a day was exported to the lake and the warehouse partition still carries the exported stamp
- WHEN the retirement decision is taken past the service window
- THEN the day MUST be retirable and no partition MUST be held
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_an_exported_partition_past_the_window_is_retirable

#### Scenario: a partition inside the service window is held

- GIVEN a held partition on a day after the last day past the service window, exported or not, and a catalog without the export manifest
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `in_window`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_a_partition_inside_the_service_window_is_held

#### Scenario: an unexported partition is held

- GIVEN a held partition whose day the export manifest holds no revision for
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `not_exported`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_an_unexported_partition_is_held

#### Scenario: a warehouse partition changed since its export is held

- GIVEN a held partition whose stamp differs from the latest revision's stamp
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `source_changed`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_a_warehouse_partition_changed_since_export_is_held

#### Scenario: a lake partition disagreeing with the manifest is held

- GIVEN a held partition whose warehouse stamp matches the latest revision while the lake rows no longer stamp as that revision
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `lake_mismatch`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_a_lake_partition_disagreeing_with_the_manifest_is_held

### Requirement: Hot-Path Windows Are Judged Against The Stage Budget

A hot-path window MUST be judged against the target stage budget at the 99th percentile: ingest 1.5 s, normalize 0.7 s, aggregate 2.0 s and publish 0.8 s. A latency above its stage's budget counts as over; a latency equal to it does not. A stage over budget for three consecutive windows ending at the latest window MUST name the first action of the target degradation order, and a stage within budget in a later window MUST reset its streak.

#### Scenario: a stage over its budget is reported

- GIVEN a window whose ingest latency is above 1.5 s and whose other stages are within their budgets
- WHEN the window is judged
- THEN ingest MUST be the only stage reported over budget and the total MUST be the sum of the four stages
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_a_stage_over_its_budget_is_reported

#### Scenario: a latency at the budget is within it

- GIVEN a window whose stage latencies equal their budgets
- WHEN the window is judged
- THEN no stage MUST be over budget and no degradation MUST be named
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_a_latency_at_the_budget_is_within

#### Scenario: three consecutive over-budget windows name the first degradation action

- GIVEN three consecutive windows ending at the latest in which the same stage is over its budget
- WHEN the windows are judged
- THEN that stage MUST be breached and the first action of the target degradation order MUST be named
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_three_consecutive_over_budget_windows_name_the_first_action

#### Scenario: a stage back within budget resets its streak

- GIVEN a stage over budget in two windows, within budget in the next, and over again in the latest
- WHEN the windows are judged
- THEN the stage MUST not be breached and no degradation MUST be named
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_a_stage_back_within_budget_resets_its_streak

#### Scenario: an invalid window is refused

- GIVEN no windows, a window missing a stage or naming another, a negative or non-numeric latency, or a threshold below one
- WHEN the windows are judged
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_an_invalid_window_is_refused

### Requirement: A Compare Is Identified By What It Judged

An evidence reference MUST identify the dataset, both sources, the cutoffs and the compared inputs
of its compare. A compare run again at a published cutoff, on the same inputs, rules and contract,
MUST give the published verdict.

#### Scenario: an evidence reference identifies the compared inputs

- GIVEN two partitions of one dataset compared at one cutoff
- WHEN their evidence rows are built
- THEN their references MUST differ, and a compare of the same inputs run again MUST have the same
  reference
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_an_evidence_reference_identifies_its_inputs

#### Scenario: a rerun gives the published verdict

- GIVEN a verdict that supersedes an earlier one, and a rerun at its cutoff that has it as the
  previous verdict
- WHEN the compare runs
- THEN its verdict MUST equal the published one and MUST NOT supersede itself
- AND a compare under another rule version MUST supersede it
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_rerun_gives_the_published_verdict,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_another_rules_verdict_at_the_same_cutoff_is_superseded

### Requirement: A Warehouse Projection Is Rebuilt By A Full Scan Of The Lake

A warehouse projection MUST be rebuilt by warming back every day the lake export manifest lists for the table, at the current state or a pinned snapshot. Each day whose recorded mark differs MUST be loaded and its read-back verified before the mark is recorded, a day whose mark matches MUST be skipped, and a rebuild MUST NOT write to the lake.

#### Scenario: a rebuild loads every exported day and records its mark

- GIVEN a lake holding exported days and a projection holding no mark for them
- WHEN the projection is rebuilt
- THEN every listed day MUST be loaded, verified and recorded
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_rebuild_loads_every_exported_day

#### Scenario: a second rebuild skips every day

- GIVEN a rebuild recorded every day's mark
- WHEN the rebuild runs again
- THEN no day MUST be loaded and every day MUST be reported unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_second_rebuild_skips_every_day

#### Scenario: a lake listing no day for the table rebuilds nothing

- GIVEN a catalog without the export manifest, or one whose manifest lists no day for the table
- WHEN the projection is rebuilt
- THEN the result MUST be empty and the target MUST be untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_lake_listing_no_day_rebuilds_nothing

#### Scenario: a pinned snapshot pins the rebuild

- GIVEN a later export exists after the pinned snapshot
- WHEN the projection is rebuilt at that snapshot
- THEN the manifest and the rows MUST be read at the snapshot and the later day MUST not be loaded
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_pinned_snapshot_pins_the_rebuild

#### Scenario: a read-back that stamps differently is refused and not recorded

- GIVEN a target whose read-back stamps differently from the manifest
- WHEN the projection is rebuilt
- THEN it MUST raise `LakeError` and record no mark
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_read_back_that_stamps_differently_is_refused_and_not_recorded

### Requirement: Retirable Warehouse Partitions Are Dropped In The Warehouse

A warehouse day the retirement decision marks retirable MUST be dropped from the warehouse only after its rows stamp the same again just before the drop; a day whose rows changed in between MUST be held as `source_changed` and MUST NOT be dropped. A drop MUST fail when the warehouse still holds rows for the day, and the days a retirement reports as deletable MUST be the days it dropped.

#### Scenario: exported partitions past the window are dropped from the warehouse

- GIVEN days exported to the lake and reconciled with the export manifest, held in the warehouse past the service window
- WHEN the warehouse is retired
- THEN the days MUST be dropped from the warehouse and MUST be reported deletable
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_retire_drops_exported_days_past_the_window

#### Scenario: partitions inside the service window are kept

- GIVEN a warehouse holding days exported and inside the service window
- WHEN the warehouse is retired
- THEN the days MUST stay in the warehouse and MUST be held as `in_window`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_retire_keeps_days_inside_the_window

#### Scenario: a day that changed before its drop is kept

- GIVEN a day retirable at the decision whose warehouse rows gain rows before the drop
- WHEN the warehouse is retired
- THEN the day MUST be held as `source_changed` and MUST NOT be dropped
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_retire_keeps_a_day_that_changed_before_its_drop

#### Scenario: a day the manifest does not hold stays in the warehouse

- GIVEN a warehouse day past the service window the export manifest holds no revision for
- WHEN the warehouse is retired
- THEN the day MUST stay in the warehouse and MUST be held as `not_exported`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_retire_keeps_a_day_the_manifest_lacks

#### Scenario: a second retirement drops nothing

- GIVEN a warehouse whose retirable days a retirement already dropped
- WHEN the warehouse is retired again
- THEN no day MUST be dropped and nothing MUST be reported deletable
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_a_second_retirement_drops_nothing

#### Scenario: a day that still holds rows after its drop is refused

- GIVEN the warehouse reports rows remaining for a day after its delete
- WHEN the day is dropped
- THEN the drop MUST raise `LakeError`
- Acceptance:
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_drop_day_refuses_a_day_that_still_holds_rows

#### Scenario: the drop deletes the day and counts its rows again

- GIVEN a DolphinDB lake source bound to its table
- WHEN one day is dropped
- THEN the day's rows MUST be deleted and the day's rows MUST be counted again
- Acceptance:
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_drop_day_deletes_the_day_and_reads_it_back

### Requirement: Orca Stream Graph Declares Its Keyed Public Output

An Orca stream graph MUST be declared from one source stream table, one time-series window engine
and one public output stream table, and MUST report `exactly_once` only when the public output
keys on the engine's time column and key column and `at_least_once` otherwise. The rendered
DolphinDB script MUST create the source, the engine and the output — a `keyedBuffer` naming the
keys or a plain `buffer` — and submit the graph.

#### Scenario: a keyed public output reports exactly-once and renders a keyed buffer

- GIVEN a tick stream table as the source and a public output keyed on the engine's time column `ts` and key column `symbol`
- WHEN the graph is declared and rendered
- THEN it MUST report `exactly_once` and its script MUST carry a `keyedBuffer` output naming `symbol` and `ts`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_keyed_output_reports_exactly_once_and_renders_a_keyed_buffer,
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_the_rendered_script_creates_the_source_engine_and_output_and_submits

#### Scenario: an unkeyed public output reports at-least-once and renders a plain buffer

- GIVEN a public output with no key columns
- WHEN the graph is declared and rendered
- THEN it MUST report `at_least_once` and its script MUST carry a plain `buffer` output
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_an_unkeyed_output_reports_at_least_once_and_renders_a_plain_buffer

### Requirement: A Stream Graph That Cannot Be Addressed Is Refused

A stream graph declaration MUST be refused with `ValueError` when a time or key column is not a
source column, a keyed output does not key on both the engine's time and key columns, a name is
not an identifier, two of the graph, source and output names coincide, a column type is not a
supported stream type, a column name repeats, the window or step is not a positive integer, the
metric text is empty or breaks its expression, or the source has no column.

#### Scenario: a time or key column outside the source is refused

- GIVEN an engine time column or key column that the source does not have
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the column
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_key_or_time_column_outside_the_source_is_refused

#### Scenario: a keyed output must key on the engine's time and key columns

- GIVEN a keyed output whose keys omit one of the engine's time or key columns, add another column, or name a column outside them
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the engine's time and key columns
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_keyed_output_must_key_on_the_engine_time_and_key_columns

#### Scenario: a duplicate column, an unsupported type or an empty source is refused

- GIVEN a source with a repeated column name, a column of a type outside the supported stream types, or no columns
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the offending value
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_duplicate_column_an_unknown_type_or_an_empty_source_is_refused

#### Scenario: a name that is not an identifier is refused

- GIVEN a graph, source, output, column, engine time column or engine key column, or output key name that is not an identifier
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the offending name
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_non_identifier_name_is_refused

#### Scenario: colliding graph, source and output names are refused

- GIVEN a graph name or output name equal to the source name or to the graph name
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the three names
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_colliding_graph_source_and_output_names_are_refused

#### Scenario: a string of key columns is refused

- GIVEN one string where a sequence of key column names belongs, on an output or in deduplication
- WHEN the declaration is built or the rows are deduplicated
- THEN it MUST raise `TypeError` instead of treating the string as its characters
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_string_of_key_columns_is_refused

#### Scenario: a non-positive window or step or an empty metric is refused

- GIVEN a window or step that is not a positive integer, a boolean among them, or a metric text that is empty, multi-line or carries `]>`
- WHEN the graph is declared
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_non_positive_window_or_step_or_an_empty_metric_is_refused

### Requirement: Repeated HA Stream Table Rows Deduplicate By Key

Rows delivered by an HA stream table write, which may repeat, MUST be deduplicated by their key
columns: one row per key survives, the last row seen for that key, in first-seen key order. An
empty key list, a repeated key column, a row missing a key column or an unhashable key value MUST
be refused with `ValueError`.

#### Scenario: a repeated key collapses to its last row

- GIVEN rows where a key appears more than once, between rows of other keys
- WHEN the rows are deduplicated by that key
- THEN one row per key MUST remain: the last row of each key, in the order its key first appeared
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_repeated_rows_collapse_to_the_last_row_of_each_key

#### Scenario: a key that cannot address a row is refused

- GIVEN an empty key list, a repeated key column, a row missing a key column or a key value that cannot be hashed
- WHEN the rows are deduplicated
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_deduplication_refuses_an_empty_repeated_or_missing_key

### Requirement: Verified OIDC claims map to one principal and one team

The kit MUST map verified OpenID Connect claims to exactly one principal of the four kinds and
exactly one team, taking the team only from the verified token's organization claim, and MUST
refuse claims with a missing or unknown principal kind, a missing team, or an agent whose actor is
missing or equals its subject. Signature, issuer, audience and expiry verification belong to the
edge that verifies the token; the mapper MUST NOT admit a principal without a team.

#### Scenario: Verified claims map to one principal and one team

- GIVEN verified claims for each of the four principal kinds with a team claim
- WHEN the claims are mapped
- THEN the principal kind, subject, team and agent actor and on-behalf fields MUST be returned
- Acceptance:
  tests/unit/di_effect_governance/test_oidc_claims.py::test_verified_claims_map_to_one_principal_and_one_team

#### Scenario: Invalid claims are refused

- GIVEN claims with an unknown principal kind, a missing team, or an agent actor equal to its
  subject
- WHEN the claims are mapped
- THEN each claim set MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_oidc_claims.py::test_claims_without_a_team_or_with_an_invalid_agent_are_refused

### Requirement: Zitadel Actions v2 payloads map to claim responses

The kit MUST map a Zitadel Actions v2 token-function payload to an `append_claims` response for
the kind, actor and on-behalf-of claim names of the claim contract, taking only user metadata
whose keys equal those names, base64-decoding each value and returning the claims in contract
order.

#### Scenario: Metadata claims fill append claims in contract order

- GIVEN a Zitadel Actions v2 payload whose user metadata holds the kind, actor and on-behalf-of
  claims base64-encoded plus an unrelated key
- WHEN the payload is mapped
- THEN the response MUST carry only those three claims, decoded, in contract order
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_metadata_claims_fill_append_claims_in_contract_order

#### Scenario: Invalid payloads are refused

- GIVEN a payload without metadata, a custom contract and invalid payloads (non-mapping payload,
  non-list metadata, an entry without a string key, a non-string, non-base64 or empty value, a
  duplicate key)
- WHEN they are mapped
- THEN a payload without metadata MUST return no claims, a custom contract MUST name the mapped
  keys, and each invalid payload MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_payload_without_metadata_returns_no_claims,
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_custom_contract_names_the_mapped_metadata_keys,
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_invalid_payloads_are_refused

### Requirement: DolphinDB OAuth 2.0 bridge adds the scope and forwards token and userinfo

The kit MUST provide a WSGI bridge for DolphinDB's OAuth 2.0 client-credentials login whose
`/token` path forwards a form POST adding the configured scope when none is given and whose
`/userinfo` path forwards a bearer GET to the configured userinfo endpoint.

#### Scenario: Token requests gain the scope

- GIVEN a bridge and a token request without a scope
- WHEN the bridge forwards it
- THEN the upstream MUST receive the form fields plus the configured scope and the upstream
  status, content type and body MUST pass through
- Acceptance:
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_token_request_gains_the_scope_and_passes_the_response_through

#### Scenario: Scope, userinfo and errors

- GIVEN a token request with a scope, a custom scope, a bearer userinfo request, wrong paths or
  methods, an upstream error and an unreachable upstream
- WHEN the bridge forwards them
- THEN an existing scope MUST be kept, userinfo MUST carry the bearer header, other paths or
  methods MUST be refused without an upstream call, and upstream errors MUST pass through while
  an unreachable upstream MUST return 502
- Acceptance:
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_a_token_request_with_a_scope_keeps_it_and_a_custom_scope_is_used,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_userinfo_is_forwarded_with_the_bearer_token,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_wrong_path_or_method_is_refused_without_an_upstream_call,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_an_upstream_error_status_is_passed_through,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_unreachable_upstream_returns_bad_gateway

### Requirement: OIDC access tokens verify against the provider JWKS before claim mapping

The kit MUST verify an OpenID Connect JWT access token against the provider JWKS before mapping
its claims: the header algorithm MUST be in the allowed list (default RS256), the signing key
MUST be selected by its key id, the signature, issuer, audience and expiry MUST verify, and the
token MUST carry a non-empty `jti` claim. It MUST refuse a token that fails any check, and MUST
NOT admit a principal whose claims the mapper refuses.

#### Scenario: A verified token maps its claims to one principal

- GIVEN a verifier with an issuer, an audience and JWKS keys, and a token signed by a JWKS key
  with the issuer, audience, expiry and principal claims
- WHEN the token is verified and mapped
- THEN the verified claims MUST be returned and the principal MUST carry the token's kind,
  subject, team and agent fields
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_a_token_verifying_against_the_jwks_maps_to_one_principal

#### Scenario: Bad tokens are refused

- GIVEN tokens with a wrong issuer, wrong audience, expired or missing expiry, missing subject,
  tampered signature, alg none, a disallowed algorithm, unknown or missing key id, or malformed
  text
- WHEN each token is verified
- THEN each MUST raise a token verification error
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_tokens_with_a_bad_signature_algorithm_issuer_audience_or_expiry_are_refused

#### Scenario: The key is selected by key id from a rotated key set

- GIVEN a JWKS with two keys and a token signed by one of them
- WHEN the token is verified
- THEN the key whose key id matches MUST verify it, and a token whose key id names another
  key MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_a_rotated_key_set_selects_the_key_by_kid

#### Scenario: A verified token without a valid principal claim is refused

- GIVEN a validly signed token without the team claim or with an unknown kind claim
- WHEN its claims are mapped
- THEN the mapping MUST refuse it
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_a_verified_token_without_a_valid_principal_claim_is_refused

#### Scenario: An ID token without a jti claim is refused

- GIVEN an ID-token-shaped token signed by a JWKS key with the issuer, the audience shared with
  the access token, the principal claims and no `jti`, a token with a blank `jti` and a token
  with a non-string `jti`
- WHEN each token is verified
- THEN each MUST raise a token verification error
- Acceptance:
  tests/unit/di_effect_governance/test_token_verification.py::test_an_id_token_without_a_jti_claim_is_refused

### Requirement: The gateway edge authenticates bearer tokens against a cached provider key set and serves the read gateway

The kit MUST provide a WSGI gateway edge that authenticates each request's bearer token
with the OIDC token verifier against a cached provider discovery document and JWKS, and serves
the read gateway's visible table listing and read admission. It MUST answer 401 without a
valid bearer token and 403 for a read the gateway denies, reload the key set for an unknown
key id at most once per cooldown, and keep cached keys in use while a reload fails.

#### Scenario: A bearer token lists visible tables and admits a read

- GIVEN a gateway edge whose issuer serves a discovery document and JWKS, a policy list that
  admits the token's principal, and a bearer token signed by a JWKS key
- WHEN the client calls the table listing with a purpose and candidates and then asks to read
  an allowed table
- THEN the listing MUST return only the visible tables and the read MUST return the admitted
  table, read mode, purpose and policy version, with one discovery and JWKS fetch cached across
  both requests
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_a_bearer_token_lists_visible_tables_and_admits_a_read

#### Scenario: Bad tokens and denied requests are refused by status

- GIVEN missing, non-bearer, malformed, wrongly scoped, expired or unknown-key-signed tokens,
  a read of a table without a rule, a direct bucket read, invalid bodies and unknown paths or
  methods
- WHEN each request reaches the edge
- THEN each MUST get 401 with a bearer challenge, 403, 400, 404 or 405 as its case requires
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_bad_tokens_and_denied_requests_are_refused_by_status

#### Scenario: A rotated signing key is fetched after the cooldown

- GIVEN a cached key set without the token's key id and a provider that now publishes that key
- WHEN a token signed by the new key arrives before and after the refresh cooldown
- THEN the edge MUST refuse it before the cooldown without a fetch and MUST fetch the key set
  and admit it after the cooldown, caching the new set afterwards
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_a_rotated_signing_key_is_fetched_after_the_cooldown

#### Scenario: An unreachable provider is reported and cached keys stay usable

- GIVEN an edge with cached keys and a provider that has become unreachable
- WHEN a request arrives after the cache TTL on that edge and a request arrives at a fresh edge
- THEN the cached keys MUST still verify the token and the fresh edge MUST answer 503
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_an_unreachable_provider_is_reported_and_cached_keys_stay_usable

#### Scenario: Invalid edge configuration is refused

- GIVEN a blank or non-http issuer, a blank audience, or a negative TTL or cooldown
- WHEN the edge is constructed
- THEN construction MUST raise a value error
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_edge.py::test_invalid_edge_configuration_is_refused

### Requirement: The kit provides a runnable gateway service that serves the gateway edge over HTTP

The kit MUST provide a gateway service object and a module entry point that load a JSON policy
list file, build the gateway edge from the given issuer, audience and policy list, and serve it
on a standard library WSGI server. It MUST print the listening URL before serving and MUST
refuse an invalid host, port or policy payload. The policy list payload MUST round-trip its
model and refuse unknown keys and wrong types.

#### Scenario: A policy list round-trips through its payload

- GIVEN a policy list and payloads with an unknown key or a wrong type
- WHEN each payload is loaded
- THEN the valid payload MUST rebuild the policy list and each bad payload MUST raise
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_a_policy_list_round_trips_through_its_payload_and_refuses_bad_payloads

#### Scenario: The service answers HTTP requests over a bound socket

- GIVEN a running provider stub, a policy list file and a service built from the parsed flags
- WHEN a client sends a bearer-token request and an unauthenticated request to the bound server
- THEN the token request MUST return 200 with the visible tables and the unauthenticated
  request MUST return 401
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_the_service_serves_http_requests_on_a_real_socket

#### Scenario: The module entry point runs as a process

- GIVEN the gateway service module started as a subprocess with port 0 and a policy list file
- WHEN the process prints its listening URL and a client sends a bearer-token request
- THEN the request MUST return 200 with the visible tables
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_the_module_entrypoint_runs_as_a_process_and_answers_over_http

#### Scenario: Invalid service configuration is refused

- GIVEN a policy file with an unknown key, a non-object policy file, or an invalid host or port
- WHEN the service is built or constructed
- THEN each MUST raise
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_invalid_service_configuration_is_refused

### Requirement: The policy list's team-scoped grants project to the native owners' team declarations

The kit MUST project a policy list's teams to a native team declaration for the Kubernetes,
OpenMetadata and DolphinDB owners from the policy list alone, with no native API call and no
runtime decision point. Each declaration MUST carry a native name from one team slug rule and
refuse an empty or over-long slug. Teams MUST be in sorted order; the gateway declaration stays
the policy list payload.

#### Scenario: Each team gets a Kubernetes namespace, an OpenMetadata team and a DolphinDB group

- GIVEN a policy list with two teams and their rules
- WHEN the three projections run
- THEN each MUST return one declaration per team in sorted team order named `di-team-<slug>`, the
  Kubernetes manifest MUST carry the team annotation, and the OpenMetadata team payload MUST carry
  the team as displayName and the Group team type
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_each_team_projects_to_a_kubernetes_namespace_openmetadata_team_and_dolphindb_group

#### Scenario: A DolphinDB group carries only the mapped privileges

- GIVEN a policy list whose team rules use read, write and other actions
- WHEN the DolphinDB projection runs
- THEN each read action MUST grant TABLE_READ and each write action TABLE_WRITE with the rule
  resource kept, and every other action MUST be listed as unmapped
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_dolphindb_groups_map_measured_privileges_and_list_unmapped_actions

#### Scenario: A team that cannot form a slug is refused and a collision stays visible

- GIVEN teams that reduce to an empty slug or to a slug longer than 22 characters, and two
  teams that reduce to the same slug
- WHEN a projection runs
- THEN the invalid teams MUST be refused and the colliding pair MUST both appear with the same
  native name
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_a_team_yielding_an_invalid_slug_is_refused_and_a_collision_stays_visible

#### Scenario: An empty policy list yields no declarations

- GIVEN a policy list with no rules
- WHEN the projections run
- THEN each MUST return no declaration
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_a_policy_list_without_rules_yields_no_declarations

### Requirement: The gateway records each read decision in the audit log

When `AgentReadGateway` is given an audit log, MUST it record one closed `AuditEvent` per read
decision: an admitted read as `allow` with the principal's fields, table, read mode, purpose,
policy version and admitting rule id, and a refused read as `deny` with its reason code. A
malformed request MUST raise `ValueError` and record nothing, and a failed log write MUST
refuse the read, which the gateway edge answers with 503 `audit_unavailable`.

#### Scenario: An admitted read is recorded with its identity, purpose, mode, policy version and rule

- GIVEN a read the policy list admits for the principal's team
- WHEN the gateway admits it with an audit log
- THEN one `allow` record MUST carry the subject, team, actor, acting-on-behalf-of, auth
  method, purpose, read mode, policy version and matched rule id and be found by the log's
  filters
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_audit.py::test_an_admitted_read_is_recorded_with_identity_purpose_mode_policy_version_and_rule

#### Scenario: A refused read is recorded with its reason code

- GIVEN a direct bucket read and a read of another team's table
- WHEN the gateway refuses each with an audit log
- THEN each MUST leave one `deny` record with reason code `direct_bucket_read` or
  `access_denied` and the principal's team
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_audit.py::test_a_refused_read_is_recorded_with_its_reason_code

#### Scenario: A malformed request records nothing and a failed log write refuses the read

- GIVEN an invalid read mode, a blank table and a log whose file cannot be written
- WHEN the gateway handles each
- THEN the malformed requests MUST raise `ValueError` with no record, the failed write MUST
  refuse the read with the log's error and the gateway edge MUST answer 503
  `audit_unavailable`
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_audit.py::test_a_malformed_request_records_nothing_and_a_failed_log_write_refuses_the_read,
  tests/unit/di_effect_governance/test_gateway_audit.py::test_the_edge_answers_503_when_the_audit_record_cannot_be_written

### Requirement: The gateway service audits its served reads

`build_service` MUST give the gateway an audit sink and, with `--audit-db FILE`, build the
append-only SQLite store; `GatewayService.audit_sink` MUST return the sink. Without a file the
sink MUST hold the records in memory.

#### Scenario: The service records each served read decision in memory or in the audit file

- GIVEN a gateway service built with `--audit-db FILE`, a second one without it and a signed
  bearer token
- WHEN an admitted read and a refused read are served by the first and a read by the second
- THEN the SQLite audit store at FILE MUST hold one allow and one deny record of the first,
  and the second service's in-memory sink MUST hold its read's record
- Acceptance:
  tests/unit/di_effect_governance/test_audit_store.py::test_the_service_records_each_served_read_decision_in_the_audit_store

### Requirement: The controlled writer records each write decision in the audit log

When `ControlledWriter` is given an audit log, MUST it record one closed `AuditEvent` per write
decision: an admitted write as `allow` with the writer's declaration and the principal's
identity fields, the catalog and the target, and a refused write as `deny` with reason code
`not_writer_account` or `outside_prefix`. A malformed target MUST raise `ValueError` and record
nothing, and a failed log write MUST refuse the write.

#### Scenario: An admitted write is recorded with its declaration and target

- GIVEN a controlled writer with its purpose and policy version and its service account
- WHEN the writer admits an in-prefix target with an audit log
- THEN one `allow` record MUST carry the subject, team, purpose, policy version, catalog and
  target, no read mode and the empty pin vector, and be found by the log's filters
- Acceptance:
  tests/unit/di_effect_governance/test_writer_audit.py::test_an_admitted_write_is_recorded_with_its_declaration_and_target

#### Scenario: A refused write is recorded with its reason code

- GIVEN an agent principal and a target outside the declared prefix
- WHEN the writer refuses each with an audit log
- THEN each MUST leave one `deny` record with reason code `not_writer_account` or
  `outside_prefix` and the principal's team
- Acceptance:
  tests/unit/di_effect_governance/test_writer_audit.py::test_a_refused_write_is_recorded_with_its_reason_code

#### Scenario: A malformed target records nothing and a failed log write refuses the write

- GIVEN a target with a `..` segment, a target with an empty segment and a log whose file cannot
  be written
- WHEN the writer handles each
- THEN the malformed targets MUST raise `ValueError` with no record and the failed write MUST
  refuse the write with the log's error
- Acceptance:
  tests/unit/di_effect_governance/test_writer_audit.py::test_a_malformed_target_records_nothing_and_a_failed_log_write_refuses_the_write

### Requirement: The audit record's durable store is an append-only SQLite database

The kit MUST provide an audit store backed by one SQLite database file: one row per closed
`AuditEvent`, the pin vector and obligations as JSON, and `find` over subject, team, actor,
purpose, policy version, read mode and the pin vector. The database MUST refuse every update
and delete, and a failed write MUST raise `OSError`.

#### Scenario: Records are stored, found and cannot be rewritten

- GIVEN an audit store file with one admitted read, one refused read and one write record
- WHEN each record is stored and then filtered
- THEN each MUST be found by its own filters in insertion order, an update or delete MUST be
  refused by the database and a failed write MUST raise `OSError`
- Acceptance:
  tests/unit/di_effect_governance/test_audit_store.py::test_records_are_stored_found_and_cannot_be_rewritten

### Requirement: The projected DolphinDB groups and grants are applied through the DolphinDB API

The kit MUST apply the projected DolphinDB team declarations through a script runner: create
each group whose name is not in `getGroupList()`, re-issue every mapped privilege `grant`, and
report the created groups, the existing groups, the grants issued and the unmapped actions. It
MUST refuse a group name, resource or privilege outside its safe literal set before running any
script.

#### Scenario: Missing groups are created and every grant is re-issued idempotently

- GIVEN two projected team groups, one already present on the server, from a policy list with
  mapped and unmapped actions
- WHEN the declarations are applied twice through a runner
- THEN the first run MUST create only the missing group and issue every grant once, the
  second run MUST create nothing and issue the same grants, and the result MUST report the
  existing group and the unmapped actions
- Acceptance:
  tests/unit/di_effect_governance/test_native_provisioning.py::test_missing_groups_are_created_and_every_grant_is_reissued_idempotently

#### Scenario: An unsafe literal is refused before any script runs

- GIVEN a group name with a quote, a resource with a space and a privilege outside the mapped
  set
- WHEN the declarations are applied
- THEN each MUST raise `ValueError` with the runner called no time
- Acceptance:
  tests/unit/di_effect_governance/test_native_provisioning.py::test_an_unsafe_literal_is_refused_before_any_script_runs

### Requirement: The projected OpenMetadata teams are applied through the OpenMetadata API

The kit MUST apply the projected OpenMetadata team payloads through the server's team endpoint:
PUT each payload to `/v1/teams` and report the created teams and the existing teams. It MUST
refuse a payload whose name, display name or team type is outside its safe set before sending
any request.

#### Scenario: Teams are created and a re-run reports them as existing

- GIVEN two projected team payloads from a policy list and a client where the first PUT of
  each team answers 201 and the second answers 200
- WHEN the payloads are applied twice
- THEN the first run MUST report both teams as created, the second MUST report both as
  existing, and each run MUST PUT each team once
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata_provisioning.py::test_teams_are_created_and_a_rerun_reports_them_as_existing

#### Scenario: An unsafe payload is refused before any request

- GIVEN a payload with a space in the name, an empty display name and a team type other than
  `Group`
- WHEN the payloads are applied
- THEN each MUST raise `ValueError` with no request sent
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata_provisioning.py::test_an_unsafe_payload_is_refused_before_any_request

### Requirement: The projected Kubernetes Namespace manifests are applied through kubectl

The kit MUST apply the projected Kubernetes Namespace manifests through a kubectl runner: apply
each manifest once and report the created, configured and unchanged namespaces. It MUST refuse a
manifest outside its safe set before applying any, and raise `RuntimeError` when kubectl's
answer is not a `namespace/<name>` line with one of the three words.

#### Scenario: Namespaces are created and a re-run reports them unchanged

- GIVEN two projected Namespace manifests from a policy list and a runner whose first apply of
  each name answers `created` and second answers `unchanged`
- WHEN the manifests are applied twice
- THEN the first run MUST report both as created, the second MUST report both as unchanged, and
  each run MUST apply each manifest once
- Acceptance:
  tests/unit/di_effect_governance/test_kubernetes_provisioning.py::test_namespaces_are_created_and_a_rerun_reports_them_unchanged

#### Scenario: An unsafe manifest is refused before any apply

- GIVEN a manifest with a space in the name, a manifest whose kind is not Namespace and a
  manifest with a non-string annotation
- WHEN the manifests are applied
- THEN each MUST raise `ValueError` with the runner called no time
- Acceptance:
  tests/unit/di_effect_governance/test_kubernetes_provisioning.py::test_an_unsafe_manifest_is_refused_before_any_apply

#### Scenario: An unexpected kubectl answer raises RuntimeError

- GIVEN a manifest and a runner whose output names another namespace or another word
- WHEN the manifest is applied
- THEN the call MUST raise `RuntimeError`
- Acceptance:
  tests/unit/di_effect_governance/test_kubernetes_provisioning.py::test_an_unexpected_kubectl_answer_is_refused

### Requirement: Zitadel Actions v2 webhook calls are verified by signature

The kit MUST verify a Zitadel Actions v2 webhook call before its payload is mapped: it MUST
parse the request's `Zitadel-Signature` header (`t=<unix seconds>` and one or more `v1=<hex>`
parts separated by commas) and accept it only when a `v1` part equals HMAC-SHA256, keyed with
the target signing key's UTF-8 bytes, over the timestamp, a dot and the raw request body bytes,
and the timestamp is no more than `tolerance` seconds before `now`. Every other call MUST raise
`ActionSignatureError`.

#### Scenario: A correctly signed call is accepted

- GIVEN a raw body, a signing key and a header computed the Zitadel way for a timestamp within
  the tolerance, including a header with an unknown key, several `v1` parts where one matches,
  a non-hex `v1` part, a non-ASCII `v1` part and a future timestamp
- WHEN the call is verified
- THEN each MUST be accepted
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_correctly_signed_call_is_accepted

#### Scenario: A tampered, wrongly keyed or stale call is refused

- GIVEN a body changed by one byte, another signing key, a timestamp one second older than the
  tolerance, a missing header, a header without a matching `v1` part (including one whose only
  `v1` part is not hex or not ASCII), a malformed pair and a non-numeric or non-ASCII-digit
  timestamp
- WHEN each call is verified
- THEN each MUST raise `ActionSignatureError`, while a timestamp exactly at the tolerance MUST
  be accepted
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_tampered_wrongly_keyed_or_stale_call_is_refused,
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_a_timestamp_at_the_tolerance_is_accepted

#### Scenario: Invalid inputs are refused

- GIVEN a blank signing key and a negative tolerance, a signing key or header that is not a
  string and a payload that is not bytes
- WHEN the call is verified
- THEN the blank key and the negative tolerance MUST raise `ActionSignatureError`, and the
  wrong types MUST raise `TypeError`
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_actions.py::test_invalid_signature_inputs_are_refused

### Requirement: The gateway service can serve from several worker processes

The gateway service MUST accept a worker count of at least one (default one) and, when it is
above one on a platform with `os.fork`, bind the socket once, print the listening line once,
fork that many worker processes sharing the socket and terminate them when the service is
interrupted or terminated. It MUST refuse a worker count that is not an integer, a boolean, a
number below one, or above one on a platform without fork.

#### Scenario: Workers above one answer requests from child processes

- GIVEN the gateway service started as a process with two workers, a policy list and a provider
  key set
- WHEN it prints its listening line and a bearer request is made
- THEN it MUST print exactly one listening line, the service process MUST have two child
  processes and the request MUST be answered with 200
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_workers_above_one_serve_requests_from_child_processes

#### Scenario: An invalid worker count is refused

- GIVEN worker counts of zero, a negative number, a boolean, a string and a count above one
  where the platform has no fork
- WHEN the service is built
- THEN each MUST be refused with `ValueError` or `TypeError`
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_invalid_worker_counts_are_refused

### Requirement: Zitadel configuration is applied through the Management and Actions v2 APIs

The kit MUST apply a Zitadel configuration declaration — team Organizations, a project, an
OIDC app, an Actions v2 target and an execution — through the Zitadel HTTP APIs: it MUST look
up each named resource by exact name and create it only when missing, set the execution on
every application, refuse an invalid declaration before any request and raise `RuntimeError`
on an unexpected answer.

#### Scenario: A first application creates and a repeat finds the resources

- GIVEN a client over a mock transport whose searches are empty on the first application and
  return the created ids on the second, and a valid declaration
- WHEN the configuration is applied twice
- THEN the first application MUST create the organization, project, app and target and set the
  execution with the target id, the second MUST create nothing and report all four as existing,
  and the execution MUST be set on both runs
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_configuration.py::test_first_application_creates_and_a_repeat_finds_the_resources

#### Scenario: An invalid declaration is refused before any request

- GIVEN declarations with a blank organization name, a non-http endpoint, an empty redirect
  URI and an execution target that differs from the declared target
- WHEN each is applied
- THEN each MUST raise `ValueError` with no request sent
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_configuration.py::test_an_invalid_declaration_is_refused_before_any_request

#### Scenario: An unexpected answer raises RuntimeError

- GIVEN a mock transport whose search answers with a server error status
- WHEN the configuration is applied
- THEN the call MUST raise `RuntimeError` naming the step and status
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_configuration.py::test_an_unexpected_answer_raises_runtime_error

### Requirement: The gateway service can terminate TLS with a certificate and key

The gateway service MUST accept a certificate path and a key path (or neither) and, when both
are set, wrap its bound listening socket in a TLS server context, announce the listening line
with `https`, and report an unreadable certificate or key as one configuration error line with
exit status 2. It MUST refuse a certificate without a key, a key without a certificate and a
blank path.

#### Scenario: HTTPS serves the gateway over a TLS socket

- GIVEN a self-signed certificate and key and the gateway service started as a process with
  both paths and port 0
- WHEN it prints its listening line and an HTTPS request without a bearer token is made
- THEN the listening line MUST name `https` and the request MUST receive the 401 answer over
  TLS
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_tls_serves_https_requests

#### Scenario: TLS configuration errors are refused

- GIVEN a certificate without a key, a key without a certificate and paths to a missing
  certificate file
- WHEN the service is built or run
- THEN the single option MUST raise `ValueError`, and the missing file MUST make the entry
  point write one error line and return status 2
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_tls_configuration_errors_are_refused

### Requirement: The gateway service runs as a container image built from the workspace

The repository MUST provide a Dockerfile that builds the gateway service image from the
workspace packages with the `oidc` extra and a non-root user, and a Compose stack that runs
that image with a policy list file, a TLS certificate and key, a worker count and an audit
database, publishing its HTTPS port on loopback only. The image MUST run the module entry
point as its entrypoint.

#### Scenario: The container serves HTTPS and verifies a bearer token

- GIVEN the Compose stack built from the workspace with a self-signed certificate and key, a
  policy list file and a stub provider reachable from the container
- WHEN an HTTPS request without a bearer token and an HTTPS request with a signed token are
  made to the published port
- THEN the first MUST receive 401 and the second MUST receive 200 listing only the allowed
  table
- Acceptance:
  tests/services/gateway/test_gateway_container.py::test_the_gateway_container_serves_https_and_verifies_a_token

#### Scenario: The container runs as a non-root user on loopback only

- GIVEN the gateway stack built from the workspace and started with a configuration directory
- WHEN its running container is inspected
- THEN its user MUST not be root, its entrypoint MUST be the gateway service module entry
  point, and its published HTTPS port MUST bind `127.0.0.1` only
- Acceptance:
  tests/services/gateway/test_gateway_container.py::test_the_gateway_container_runs_as_a_non_root_user_on_loopback

### Requirement: The governance chain is accepted end to end on one host

The repository MUST provide a Zitadel Compose stack on loopback and service tests that run the
governance chain against the real systems: the Zitadel configuration, the claims webhook, the
gateway service over HTTPS with multiple workers and the audit store, and the three team
provisions.

#### Scenario: The gateway serves a Zitadel token over TLS and records audit rows

- GIVEN the Zitadel stack started on loopback and the configuration applied with
  `apply_zitadel_configuration`, a machine user whose kind claim comes from a
  signature-checked Actions v2 webhook, and the gateway service running over TLS with two
  workers and an audit database
- WHEN the gateway receives `/tables` and `/read` requests with the machine token, a request
  for a table the policy list does not allow and a request without a token
- THEN `/tables` MUST list only the allowed table, `/read` MUST succeed for the allowed table
  and refuse the other with 403, the request without a token MUST receive 401, and the audit
  store MUST hold an allow row and a deny row for the machine subject and team
- Acceptance:
  tests/services/governance/test_governance_chain.py::test_the_gateway_serves_a_zitadel_token_over_tls_and_records_audit_rows

#### Scenario: The team provisions apply to DolphinDB and OpenMetadata from one policy list

- GIVEN one policy list with a team and a rule, and the DolphinDB and OpenMetadata systems on
  this host
- WHEN the DolphinDB and OpenMetadata provisioners apply the policy list's projections and then
  apply them again
- THEN DolphinDB MUST hold the team's group and its grant, OpenMetadata MUST hold the team
  with the team's display name, and the second apply MUST report nothing new
- Acceptance:
  tests/services/heavy/test_governance_provisions.py::test_the_team_provisions_apply_to_dolphindb_and_openmetadata

#### Scenario: The team provisions apply to Kubernetes from one policy list

- GIVEN one policy list with a team and a rule, and the OrbStack Kubernetes cluster on this host
- WHEN the Kubernetes provisioner applies the policy list's Namespace manifest and then applies
  it again
- THEN Kubernetes MUST hold the team's namespace with the team annotation, and the second apply
  MUST report the namespace unchanged
- Acceptance:
  tests/services/heavy/test_governance_provisions.py::test_the_team_provisions_apply_to_kubernetes
