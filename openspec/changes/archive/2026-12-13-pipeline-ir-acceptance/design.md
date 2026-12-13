# Design: Bind Pipeline IR To The Compilation Boundary Its Tests Already Guard

## Context

Eight test surfaces already guard the capability, and none of them is named by the spec:

| Test surface | What it guards |
| --- | --- |
| `tests/unit/di_effect_data/ir/test_pipeline_ir.py` | build and CAS determinism, envelope binding, the envelope's key set, caller refusal, `sql.steps` |
| `test_compiled_source_models.py` | compiled plan and source models, provider-policy facets, task bindings, topology |
| `test_projection_bundle.py` | one precompiled source to many adapters; raw specs refused |
| `test_export_boundaries.py` | `build_export_payload` privacy; adapters do not import `PipelineSpec` |
| `test_adapter_contracts.py` | adapters export precompiled sources, reject raw specs, keep asset bindings |
| `test_provider_registry.py`, `test_provider_policies.py` | the registry is the fact source; adapters redeclare nothing; provider policies are compiled facets |
| `test_{airflow,dagster,prefect,dolphinscheduler}_adapter.py` | each provider's payload parity and semantics |
| `tests/integration/examples/test_dagster_code_location.py` | Dagster's own loader, jobs, schedules, sensor |

Two clauses have no carrier. "Backend Role Membranes Guard Capability And Proof Backends" names
proof graphs, workflow engines, metadata portals, and agent platforms. The only role membranes this
repository records cover the data platform's selected frameworks — SeaTunnel, DolphinDB, OpenMetadata
and Polars — in `di_effect_data.platform.target_architecture`, read by `target_topology_boundary.py`
and bound under `ir-governance`. No membrane exists for a proof graph, a workflow engine, or an agent
platform, and nothing measures a backend pilot before promotion. The capability-rail requirement's
second scenario carries a planning rule no test can refuse.

## Goals / Non-Goals

- Goal: every remaining scenario is named by a test that fails when its clause is broken.
- Goal: the spec states only what the repository enforces; the rest moves to this design.
- Non-goal: introducing a backend admission mechanism or a pilot-measurement record.
- Non-goal: changing adapters, the compiled plan, or any provider payload.

## Decisions

### D1 — Remove "Backend Role Membranes Guard Capability And Proof Backends"

Both scenarios describe admissions this repository does not perform: a membrane with inputs, outputs,
ownership, rollback, replacement, and deletion test for each backend candidate, and a value
measurement before promotion. The membranes the tree does record — SeaTunnel, DolphinDB, OpenMetadata
and Polars in `di_effect_data.platform.target_architecture` — are the data platform's, bound under
`ir-governance`; no backend admission beyond those frameworks has a carrier, and a backend pilot's
value is a review judgment, recorded where the decision lands.

Removing the requirement takes two scenarios with it and leaves no enforceable rule unowned: no
non-data-platform backend admission membrane exists for a test to read.

### D2 — Rewrite the capability rail's second scenario to what the compiled source carries

"Data pipeline IR remains the current proof point" asks maintainers to treat the existing path as the
reference and states when future IR families may be planned. Both halves are unrefusable: a competing
path could be added and every test stay green, and "each hop exercised by a test" is a claim about the
suite. The scenario now names what the compiled source and its export carry: the plan's IR envelope
and CAS hash produced from the spec, the same envelope and hash in the provider export payload, and
vendor output downstream from that source. `test_build_export_payload_includes_ir_artifacts` proves
the payload's envelope hash equals its CAS hash; `test_emit_pipeline_ir_binds_one_digest` proves that
hash is the stored pipeline IR's; `test_adapters_export_precompiled_source_without_recompile` keeps
the vendor artifact downstream.

The planning rule is preserved verbatim and is not asserted: "future IR families MAY be planned only
when their current-vs-target gap and proof obligations are explicitly recorded".

### D3 — Add the envelope's release and run identity as its own scenario

The audit-envelope requirement says the envelope carries `release.version` and `run_id` when the
pipeline carries them. `envelope.py` writes both from the spec's metadata and run context, and no
test reads them. A new scenario under that requirement binds a new test:
`test_the_envelope_carries_the_release_and_run_identity` builds one spec with
`release.version` metadata and a run context, emits it, and asserts both keys. The requirement's text
does not change; the scenario is the only way the sentence can be bound.

### D4 — Add one cross-provider stability test

Each adapter's own test pins its payload's order: Airflow's parity test against a local run,
Dagster's and Prefect's against `spec.ordered_step_names()`, DolphinScheduler's against the plan.
Nothing compares the four exports with each other, so "order, edges, and roots MUST remain stable
across all provider exports" is implied rather than asserted.
`test_every_provider_export_keeps_the_compiled_order` (in `test_adapter_contracts.py`, beside the
other adapter contract tests) compiles one source, exports it through all four adapters, and asserts
each payload's `order`, `edges` and `roots` equal the compiled plan's.

The test builds its pipeline with steps named `zeta`, `alpha`, `mid`, whose topological order is not
alphabetical, and asserts that fact, so a mutation that sorts any adapter's order fails. Its first
form used the suite's one-step `pipeline_spec_factory`, where a reversed order is the original and a
re-sort cannot be seen; a test that cannot see an order change proves nothing.

### D5 — Acceptance map

| Scenario | Tests |
| --- | --- |
| Stable Hashing | `test_build_pipeline_ir_is_deterministic`, `test_write_cas_json_is_deterministic` |
| Audit Trail Generation | `test_emit_pipeline_ir_binds_one_digest` |
| the envelope holds only the keys that the emitter writes | `test_emit_pipeline_ir_envelope_holds_only_written_keys`, `test_emit_pipeline_ir_takes_no_caller_keys` |
| the envelope carries the release and run identity | `test_the_envelope_carries_the_release_and_run_identity` |
| provider exports reuse one semantic compilation pass | `test_adapters_export_precompiled_source_without_recompile`, `test_compile_orchestration_plan_materializes_provider_policy_facets`, `test_platform_adapters_do_not_define_provider_policy_mapping_helpers`, `test_every_provider_export_keeps_the_compiled_order` |
| tool surfaces reuse the canonical adapter projection | `test_platform_adapters_do_not_import_pipeline_spec`, `test_compiled_source_model_does_not_import_pipeline_spec`, `test_build_projection_bundle_rejects_raw_spec_input` |
| adapter-internal payload assembly does not become a second public compiler | `test_build_export_payload_is_private_runtime_primitive`, `test_adapters_reject_raw_pipeline_specs_for_export`, `test_adapters_read_task_policy_from_the_compiled_plan`, `test_platform_adapters_do_not_define_provider_policy_mapping_helpers` |
| provider facts stay single-sourced | `test_provider_manifest_is_assembled_from_registry_descriptor`, `test_platform_adapters_do_not_redeclare_provider_manifest_facts`, `test_provider_export_format_resolution_is_registry_backed`, `test_provider_registry_is_pyproject_optional_dependency_authority` |
| capability execution has an inspectable lowering path | `test_compile_pipeline_attaches_ir`, `test_emit_pipeline_ir_builds_envelope`, `test_adapters_export_precompiled_source_without_recompile` |
| data pipeline IR remains the current proof point | `test_emit_pipeline_ir_binds_one_digest`, `test_build_export_payload_includes_ir_artifacts`, `test_adapters_export_precompiled_source_without_recompile` |
| each provider projection is derived from the shared plan | `test_airflow_adapter_export_parity` and the other two parity tests, `test_dolphinscheduler_adapter_order_matches_io_execution`, `test_airflow_adapter_projects_the_plan_schedule`, `test_build_dagster_definitions_with_stubbed_module`, `test_prefect_adapter_deployment_export`, `test_dolphinscheduler_adapter_definition_export`, `test_build_projection_bundle_projects_one_precompiled_source_to_many_adapters`, `test_platform_adapters_do_not_import_pipeline_spec` |
| The code location loads with its sensor | `test_the_code_location_loads_with_its_jobs_schedules_and_sensor` |
| A sensor names its job once | `test_build_dagster_definitions_projects_event_sensor` |
| Dagster loads the module without an attribute | `test_dagster_loads_the_module_as_a_code_location_without_an_attribute` |

### D6 — The Purpose stays

The capability's `## Purpose` already describes the engine-agnostic path from authored pipelines to
IR, envelopes, compiled sources, and projections. Nothing in this Change moves a requirement outside
it.

## Risks / Trade-offs

- The Dagster code-location scenarios bind an integration test. Dagster is in the repository's test
  group, so the session imports the module at module level and a missing or broken Dagster fails the
  session rather than skipping. The design keeps the binding to the real loader rather than
  substituting a unit double, because the requirement says the proof must load the location in
  Dagster itself.
- Removing the backend membranes leaves the admission judgment to review. A reader looking for a
  written rule finds this design and the migration note; no runtime rule changes.

## Migration Plan

The removed requirement's judgment moves to review; the enforced membrane stays bound under
`ir-governance`. The planning rule from the capability rail is preserved here, not asserted: "future IR families MAY
be planned only when their current-vs-target gap and proof obligations are explicitly recorded". No code, adapter, or
payload changes.
