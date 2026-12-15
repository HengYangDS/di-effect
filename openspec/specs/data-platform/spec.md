# data-platform Specification

## Purpose

Data-platform behaviour of the `di-effect-data`, `di-effect-adapters` and `di-effect-governance`
packages: point-in-time recovery, multi-source fusion, quant profile planning and data-quality
checks. Target engines, provider execution, metadata portals and schedulers stay optional
integrations outside this capability.

---

## Requirements

### Requirement: REQ-PIT-001

The platform MUST support point-in-time recovery.

#### Scenario: recover-point-in-time

- **WHEN** a series of CDC events are recorded in the chronicle.
- **THEN** the platform MUST be able to recover the state of any dataset at a specific PIT.
- **AND** the recovered state MUST match the expected state at that timestamp.
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_zipper.py::test_the_state_at_a_timestamp_is_recovered_from_the_zipper

### Requirement: Generic Multi-Source Fusion

Multi-source CDC fusion MUST support an arbitrary number of input sources.

#### Scenario: Generic Source Fusion Verification

- GIVEN three distinct row sets (RDBMS, CSV, API)
- WHEN `build_fused_cdc_payload` is called
- THEN the resulting payload MUST include events from all three sources correctly merged by
  timestamp
- Acceptance:
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_fused_cdc_orders_three_sources_without_mutating_rows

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

The data platform MUST treat DolphinDB as the only primary warehouse and the only primary system of
record on the selected quant-platform target path.

#### Scenario: dolphindb is primary sor

- GIVEN a platform workload lands into the selected quant data architecture
- WHEN the workload needs canonical ODS, PIT, DWD, DWS, or serving-state storage
- THEN the canonical state MUST live in DolphinDB
- AND object storage or file storage MUST remain archive, replay, or interchange surfaces only
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_selects_primary_planes,
  tests/unit/di_effect_data/platform/test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation

### Requirement: SeaTunnel Primary Ingest Plane

The data platform MUST use SeaTunnel as the primary ingest and CDC system, with Zeta as the default
engine, Flink as the bounded fallback engine, and Debezium bounded to compatibility ingress only.

#### Scenario: seatunnel is primary ingest plane

- GIVEN a source requires snapshot or CDC ingestion
- WHEN the platform defines the governed mainline runtime for that ingest path
- THEN it MUST compile or project to SeaTunnel with an explicit engine profile
- AND the default engine profile MUST be `zeta` for new platform work
- AND the `flink` profile MAY be used only when an existing Flink estate, advanced stream/state
  processing requirement, or a validated Zeta connector or feature gap justifies it
- AND Debezium MAY appear only as a bounded compatibility ingress rather than a parallel primary
  runtime
- Acceptance:
  tests/unit/di_effect_data/platform/test_target_architecture.py::test_quant_platform_target_selects_primary_planes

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

- GIVEN a target design selects SeaTunnel, OpenMetadata or another future platform centre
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
