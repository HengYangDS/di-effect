# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Write the delta with all twelve requirements restated whole, every scenario carrying its `- Acceptance:` line from the design's map. Completion: `openspec validate data-platform-acceptance --strict` passes.
- [x] 1.2 Add `data-platform` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Completion: the specification-acceptance tests pass with the new capability bound.

## 2. The tests that falsify the unobserved clauses

- [x] 2.1 `test_the_state_at_a_timestamp_is_recovered_from_the_zipper` in `tests/unit/di_effect_data/cdc/state/test_zipper.py`: a create, an update and a delete give a known payload at each of three instants when the rows' half-open valid windows are read. Fails if a superseded row keeps an open window or a window starts at the ingest time.
- [x] 2.2 `test_a_source_without_a_result_fails_naming_the_missing_result` in `tests/unit/di_effect_data/io/connectors/database/test_dolphindb.py`: a client that returns no value makes the source fail with the message that names the missing result.
- [x] 2.3 `test_the_target_boundary_names_repo_owned_evidence_first` in `tests/unit/di_effect_data/platform/test_target_topology_boundary.py`: the payload's evidence refs name the target architecture and the data-platform spec. Fails if only vendor tooling is cited.
- [x] 2.4 `test_the_blueprint_states_target_design_and_not_current_support` and `test_the_blueprint_pairs_each_target_with_current_code_and_the_missing_surface` in a new `tests/unit/repository/test_data_platform_claims.py`: the guide states it is a target design, and every row of its status table carries a non-empty current-code and missing-surface cell.
- [x] 2.5 `test_quality_engines_are_described_as_optional` in the same module: the guides state that Great Expectations and dbt are optional for the built-in checks.
- [x] 2.6 Strengthen `test_quant_platform_target_selects_primary_planes` in `tests/unit/di_effect_data/platform/test_target_architecture.py` with the Polars and Ray compute roles and the DolphinDB membrane's archive/replay fallback.
- [x] 2.7 `test_no_data_platform_surface_projects_uncompiled_specs` in `tests/unit/examples/test_orchestration_projection_surfaces.py`: no Markdown or Python file under `examples/data_platform` or `docs/guides/data-platform` calls `.export(spec`.
- [x] 2.8 `test_post_lts_target_topology_boundary_blocks_runtime_activation` asserts the four role membrane ids the topology requirement names.

## 3. Verification

- [x] 3.1 Mutation pass, one at a time, each reverted: the mutations of the design, each failing the test the design names.
- [x] 3.2 `mise run fix` exits 0; `mise run check` passes its four sessions; the new tests run with none skipped.
- [x] 3.3 `openspec validate data-platform-acceptance --strict` and `openspec validate --specs --strict` pass.
- [x] 3.4 Answer the independent review in code or in this Change's design before the archive.
