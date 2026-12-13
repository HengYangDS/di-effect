# Design: Bind Data-Platform To The Tests Its Capability Pack Already Passes

## Context

The capability spans three packages — `di-effect-data`, `di-effect-adapters` and
`di-effect-governance` — and mixes code contracts with records the product publishes: the quant
target architecture, the post-LTS topology boundary, and the guides that describe what is current
and what is target design. Twenty-one of its twenty-five scenarios are already observed by tests;
five are not, or are observed more weakly than their THEN.

The heavy DolphinDB suite already observes the sink's write and read-back, a script without a
result, and parameters read by name against a real server. The default environment runs the unit
suite only, so a binding that names a heavy test alone would not be checked by `mise run check`; the
unit tests that share the observation are named beside them where one exists.

Before adding the claim-test module, `tool-survey "documentation claims tests"` was run. It lists
`documentation-and-adrs`, `spec-aligner` and `evidence-auditor`, which advise on documented claims
and their evidence, and the `tdd` and `verifying-claims` skills from the library; none runs this
repository's guide checks. The existing suite already guards documentation structurally in
`test_orchestration_projection_surfaces.py` with `repository_root()`, so the new module follows that
pattern.

## Goals / Non-Goals

Goals:

- Every scenario names at least one test that fails when its THEN is broken.
- No requirement text or scenario changes; the capability gains acceptance lines and six tests.
- `data-platform` joins `BOUND`.

Non-Goals:

- Changing the zipper, the connectors, the platform records or the guides.
- Running the DolphinDB or pyarrow stacks locally; the heavy suite remains their owner.

## The map

| Requirement | Scenario | Tests |
| --- | --- | --- |
| REQ-PIT-001 | recover-point-in-time | `test_zipper.py::test_the_state_at_a_timestamp_is_recovered_from_the_zipper` |
| Generic Multi-Source Fusion | Generic Source Fusion Verification | `test_multi_source.py::test_fused_cdc_orders_three_sources_without_mutating_rows` |
| Quant Platform Capability Lowers Through Repo-Owned Semantics First | vendor runtimes stay downstream | `test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation`, `test_orchestration_projection_surfaces.py::test_orchestrator_docs_and_examples_precompile_before_projection` |
| | current data/orchestration path is the first capability reference implementation | `test_orchestration_projection_surfaces.py::test_orchestrator_docs_and_examples_precompile_before_projection`, `test_target_architecture.py::test_quant_platform_target_selects_primary_planes` |
| | quant platform support is capability-pack support before vendor-platform support | `test_target_topology_boundary.py::test_the_target_boundary_names_repo_owned_evidence_first`, `test_target_architecture.py::test_quant_platform_target_selects_primary_planes` |
| DolphinDB Primary System Of Record | dolphindb is primary sor | `test_target_architecture.py::test_quant_platform_target_selects_primary_planes`, `test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation` |
| SeaTunnel Primary Ingest Plane | seatunnel is primary ingest plane | `test_target_architecture.py::test_quant_platform_target_selects_primary_planes` |
| External Compute Roles | arrow polars ray dask roles are not peers | `test_target_architecture.py::test_quant_platform_target_selects_primary_planes`, `test_target_architecture.py::test_quant_platform_target_requires_role_membrane_deletion_tests` |
| Quant Target Topology Boundary Reports Contract-Only Support | target topology record preserves role membranes and deletion tests | `test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation`, `test_target_topology_boundary.py::test_the_target_boundary_names_repo_owned_evidence_first` |
| | target contract is not target backend execution | `test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation`, `test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_invalid_target_contract` |
| DolphinDB Scripts Receive Their Inputs By Name | a script without a result succeeds | `test_script.py::test_a_script_without_a_result_is_a_successful_run`, `tests/services/heavy/test_dolphindb.py::test_a_script_without_a_result_succeeds` |
| | a script reads its parameters by key | `test_script.py::test_parameters_are_uploaded_by_name_and_removed_after_the_run`, `tests/services/heavy/test_dolphindb.py::test_a_script_reads_its_parameters_by_name` |
| | the sink hands its rows to the script | `test_script.py::test_row_mappings_are_uploaded_as_a_table`, `tests/services/heavy/test_dolphindb.py::test_the_sink_appends_its_rows_through_a_session` |
| | a sink without rows runs no script | `test_dolphindb_register.py::test_a_client_sink_without_rows_runs_no_script` |
| | a source needs a value | `test_dolphindb.py::test_a_source_without_a_result_fails_naming_the_missing_result` |
| Support Claims State Current Or Target Status | selected target centers are not current support claims | `test_target_topology_boundary.py::test_post_lts_target_topology_boundary_blocks_runtime_activation`, `test_data_platform_claims.py::test_the_blueprint_states_target_design_and_not_current_support` |
| | gap registers bind target ambition to current code evidence | `test_data_platform_claims.py::test_the_blueprint_pairs_each_target_with_current_code_and_the_missing_surface` |
| Data Quality Engines Stay Optional Behind Built-In Checks | built-in checks run without an external engine | `test_builtin_checks.py::test_run_quality_checks_aggregates_builtins` |
| | data-quality engines remain optional probes | `test_integration_registry.py::test_quality_optional_dependencies_are_derived_from_registry`, `test_integration_registry.py::test_quality_engine_surface_does_not_redeclare_engine_optional_facts`, `test_data_platform_claims.py::test_quality_engines_are_described_as_optional` |
| Kolmogorov-Smirnov Drift Compares Complete Empirical Distributions | equal distributions have no distance | `test_builtin_checks.py::test_drift_ks_compares_empirical_cdf_jumps` |
| | a partial shift is measured at the complete jump | `test_builtin_checks.py::test_drift_ks_compares_empirical_cdf_jumps` |
| | disjoint distributions are at distance one | `test_builtin_checks.py::test_drift_ks_compares_empirical_cdf_jumps` |
| | a non-positive threshold is refused | `test_builtin_checks.py::test_drift_ks_validation_and_branches` |
| Integration Facts Have One Owner Per Package | optional SDK facts stay package-local | `test_integration_registry.py::test_unknown_integration_is_refused_by_its_id` (quality), the adapter, orchestration and governance registry tests |
| | connector policy semantics stay single-sourced | `test_semantics.py::test_connector_field_requirements_are_mece`, `test_semantics.py::test_policy_registry_declares_connector_requirement_keys`, `test_semantics.py::test_object_store_connector_kinds_are_canonical` |

## Decisions

### D1 PIT recovery is a property of the zipper's half-open valid window

The zipper rows carry `valid_from_ts` and `valid_to_ts`; the state at an instant is the rows whose
window contains it, with `FAR_FUTURE_TS` standing in for an open end. The test applies a create, an
update and a delete, then reads the state at three instants and asserts the payload at each. There
is no `state_at` helper, and adding one would change the product for a binding; the rows' shape is
the contract the test binds. Tables, compaction and gap repair remain out of scope, as the
blueprint's "Not in the repository" column records.

### D2 The target boundary's evidence refs are the capability-pack claim

The topology payload's `evidence_refs` name the target architecture document and the specs, and the
runtime claims stay false. The new test asserts the refs contain the data-platform spec and the
architecture before any vendor centre, so a payload that cited only vendor tooling would fail. The
existing topology test already asserts `support_claim == "target-contract-only"` and the false
runtime claims; the two together bind both clauses of the capability-pack scenario.

### D3 Documentation claims are guarded by structure, not prose

The blueprint opens by stating it is a target design and not support, and its "What Exists Today"
table pairs each target element with current code and the missing surface. The new module asserts
those facts structurally: the statement is present, the table has its three columns, and every row
carries a non-empty current and missing cell. The guide's optional-engine paragraph is asserted the
same way: the page names Great Expectations or dbt and calls the integration optional. These tests
refuse a deleted table, an emptied cell or a guide that presents an engine as required; they do not
judge wording.

### D4 Heavy-suite observations are named, not relied on alone

The sink's read-back, a script without a result, and parameters read by name are observed by the
heavy DolphinDB suite, which the default environment does not run. Where a unit test shares the
observation it is named first; the heavy test is named beside it so the record shows where the
whole clause is proved. The source-without-a-result scenario has no heavy test, so the new unit
test carries it.

### D5 Strengthened assertions, no product change

`test_quant_platform_target_selects_primary_planes` gains the Polars and Ray roles and the
DolphinDB membrane's `archive or replay surfaces remain outside primary SoR` fallback with its
`file-archive-replay` alternate. The payload already carries them; the assertions make the
External Compute Roles and DolphinDB Primary SoR scenarios falsifiable.

## Risks / Trade-offs

- The PIT test binds the row shape, not a query engine; a future helper would need its own test.
  The requirement speaks of recovering state, and the row window is how the repository represents
  it today.
- The blueprint test is a documentation structure guard; a legitimate rewrite that keeps the
  statement and the table passes, a rewrite that drops either fails. That is the signal the
  requirement wants.
- The heavy suite is not run here; its tests are named for the record, and the local proof covers
  the unit and integration gates.

## Mutation plan

Each mutation is applied alone and reverted; the test named for it must fail.

- Stop closing the previous zipper row's window on an update (leave `valid_to_ts` at
  `FAR_FUTURE_TS`): `test_the_state_at_a_timestamp_is_recovered_from_the_zipper`.
- Take `valid_from_ts` from `ingest_ts` instead of `source_ts`: the same test.
- Return an empty table from a source whose script returns no value instead of refusing:
  `test_a_source_without_a_result_fails_naming_the_missing_result`.
- Drop the data-platform spec from the topology payload's evidence refs:
  `test_the_target_boundary_names_repo_owned_evidence_first`.
- Present the blueprint as current support (remove the target-design statement):
  `test_the_blueprint_states_target_design_and_not_current_support`.
- Empty a "Not in the repository" cell: `test_the_blueprint_pairs_each_target_with_current_code_and_the_missing_surface`.
- Describe Great Expectations as a required engine: `test_quality_engines_are_described_as_optional`.
- Change the Polars role in `COMPUTE_ROLES`: `test_quant_platform_target_selects_primary_planes`.
- Remove the DolphinDB membrane's archive fallback: the same test.
- Make the KS check compare only current-vs-reference order (drop the reverse comparison):
  `test_drift_ks_compares_empirical_cdf_jumps`.
- Let a zero threshold through: `test_drift_ks_validation_and_branches`.
- Let a registry lookup for an unknown integration succeed: `test_unknown_integration_is_refused_by_its_id`.
- Drop a connector field requirement from the single owner: `test_connector_field_requirements_are_mece`.

The sink-without-rows and script-input clauses are observed by the register and script tests, whose
mutations are already exercised by their own suites; this Change adds no product behaviour to them.
