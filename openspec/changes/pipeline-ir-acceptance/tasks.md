# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Write the delta: REMOVE "Backend Role Membranes Guard Capability And Proof Backends" with its reason and migration; MODIFY "Capability Rail Uses Compiler-Led IR And Evidence As The Reference Path" with its second scenario rewritten to the exercised path; MODIFY "Mandatory Audit Envelope" with the release-and-run-identity scenario added; MODIFY the other five requirements only to carry acceptance lines. Completion: `openspec validate pipeline-ir-acceptance --strict` passes and each scenario names a real test.
- [x] 1.2 Record in the design what is not asserted: the planning rule from the capability rail, and the backend admission judgment that review now carries. Completion: the design states both and the removal's migration note names the enforced membrane.

## 2. The tests that falsify each clause

- [x] 2.1 `test_the_envelope_carries_the_release_and_run_identity` in `tests/unit/di_effect_data/ir/test_pipeline_ir.py`: a spec with `release.version` metadata and a run context emits an envelope holding both values. Fails if the envelope drops either.
- [x] 2.2 `test_every_provider_export_keeps_the_compiled_order` in `tests/unit/di_effect_orchestration/test_adapter_contracts.py`: one compiled source whose steps are named `zeta`, `alpha`, `mid` (not alphabetical) is exported through Airflow, Dagster, Prefect and DolphinScheduler; each payload's `order`, `edges` and `roots` equal the compiled plan's. Fails if one provider changes or sorts the order, or re-derives.
- [x] 2.4 `test_airflow_adapter_projects_the_plan_schedule` in `test_airflow_adapter.py`: a scheduled spec's DAG receives the plan's schedule. Fails if the projection stops expressing it.
- [x] 2.5 `test_adapters_read_task_policy_from_the_compiled_plan` in `test_adapter_contracts.py`: every adapter's task payload policy equals the compiled task's provider policy facet. Fails if an adapter re-derives policy.
- [x] 2.6 Strengthen `test_platform_adapters_do_not_import_pipeline_spec` in `test_export_boundaries.py` to report any import of `di_effect_data.pipeline.spec` under `platforms/`, not only one exact line. Fails on an aliased import.
- [x] 2.3 Give all fourteen scenarios their `- Acceptance:` line, naming the tests of the design's map, and add `pipeline-ir` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Completion: the spec-acceptance tests pass.

## 3. Verification

- [x] 3.1 Mutation pass, one at a time, each reverted: store under a fixed name; drop `release.version` from the envelope; accept a caller key; import `PipelineSpec` inside an adapter; import `di_effect_data.pipeline.spec` under an alias inside an adapter; redeclare `export_formats=` inside an adapter; sort the Airflow export's order; give the Dagster sensor a `job_name`; call `build_export_payload(` from an adapter; rename the Airflow policy helper so it escapes the name scan. Each mutation fails its expected test or tests; the sort fails the Airflow adapter's order-matching and dict-export tests and the cross-provider order test (its parity test stays green because that fixture's order is already sorted), recorded here because one adapter's sort necessarily breaks its own payload assertions; the cross-provider test catches it only because its steps are named so their topological order is not alphabetical. Re-deriving the task policy in the shared payload builder fails the behavioral test plus the two parity tests and the Airflow policy test, because every adapter reads that builder.
- [x] 3.2 `mise run fix` exits 0 and `mise run check` passes its four sessions.
- [x] 3.3 `openspec validate pipeline-ir-acceptance --strict` and `openspec validate --specs --strict` pass.
