# di-effect Examples Reference

## Proof Commands

Every public example runs as a module from the repository root:

```bash
python -m examples.core.dependency_injection.injector_basics
python -m examples.pipeline_dsl.pipeline_hello_world
python -m examples.data_platform.cdc_pit.cdc_to_pit
```

The tests run the catalog: `tests/integration/examples/test_examples_smoke.py` runs every example
that needs no service through its module form and asserts exit 0, and the unit tests under
`tests/unit/examples` check the payload builders and the stack code locations in process.

Run `python -m examples.data_platform.quant.daily_factor_pipeline` only in an integration
environment with optional e2e dependencies and services available.

---

## Canonical Subjects

| Subject        | Entry README                                         | Primary examples                                                                                                                              |
| -------------- | ---------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Core contracts | [`core/README.md`](core/README.md)                   | `dependency_injection/`, `results/`, `effects/`, `advanced/`                                                                                  |
| Pipeline DSL   | [`pipeline_dsl/README.md`](pipeline_dsl/README.md)   | `pipeline_hello_world.py`, `pipeline.py`, `pipeline_steps.py`, `spec_plan_runner.py`                                                          |
| Data platform  | [`data_platform/README.md`](data_platform/README.md) | `ingestion/`, `cdc_pit/`, `fusion/`, `quant/`, `governance/`, `observability/`, `orchestration/`, `streaming/`, `feature_store/`, `hot_path/` |

The Python workflow inventory is owned by [`example_catalog.py`][implementation-example-catalog].
[`index.md`](index.md) is the human lookup projection over that catalog.

---

## Current LTS Support Lookup

| Need                              | Current owner surface                                                                                      |
| --------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Orchestration precompile boundary | `compile_orchestration_source(...)` before provider adapters or projection bundles                         |
| Data-platform proof-kind catalog  | `DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS`, `DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS`, e2e, and spec-source paths |
| Public proof-kind catalog         | `PUBLIC_PAYLOAD_EXAMPLE_PATHS`, `PUBLIC_EXIT_CODE_EXAMPLE_PATHS`, and `PUBLIC_SPEC_SOURCE_PATHS`           |
| Runtime artifact placement        | Root `build/` homes, never under `examples/`                                                               |

Current support is profile-driven planning plus explicit local observe/advise/apply proof and
evidence closure. Provider execution, provider persistence, mutation, rollback, block mode, auto
mode, target engines, target schedulers, metadata portals, lineage systems, and model registries are
not current support.

---

## Pattern Lookup

| Pattern                           | File                                                                                                                           |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Dependency injection registration | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py)                                 |
| Dependency scopes                 | [`core/dependency_injection/injector_scopes.py`](core/dependency_injection/injector_scopes.py)                                 |
| Explicit error values             | [`core/results/result_basics.py`](core/results/result_basics.py)                                                               |
| Result composition                | [`core/results/result_patterns.py`](core/results/result_patterns.py)                                                           |
| Contextual deferred computation   | [`core/effects/effect_basics.py`](core/effects/effect_basics.py)                                                               |
| Pipeline graph export             | [`pipeline_dsl/pipeline.py`](pipeline_dsl/pipeline.py)                                                                         |
| Pipeline step decorators          | [`pipeline_dsl/pipeline_steps.py`](pipeline_dsl/pipeline_steps.py)                                                             |
| CDC to point-in-time data         | [`data_platform/cdc_pit/cdc_to_pit.py`](data_platform/cdc_pit/cdc_to_pit.py)                                                   |
| Multi-source fusion               | [`data_platform/fusion/multi_source_fusion.py`](data_platform/fusion/multi_source_fusion.py)                                   |
| Quant factor workflow             | [`data_platform/quant/daily_factor_pipeline.py`](data_platform/quant/daily_factor_pipeline.py)                                 |
| Quant compiled orchestration      | [`data_platform/quant/_daily_factor_pipeline/_orchestration.py`](data_platform/quant/_daily_factor_pipeline/_orchestration.py) |
| Quant projection bundles          | [`data_platform/quant/_daily_factor_pipeline/_projections.py`](data_platform/quant/_daily_factor_pipeline/_projections.py)     |
| Quality and lineage               | [`data_platform/governance/quality_lineage.py`](data_platform/governance/quality_lineage.py)                                   |
| Pipeline monitoring               | [`data_platform/observability/pipeline_monitoring.py`](data_platform/observability/pipeline_monitoring.py)                     |
| Orchestration with DI             | [`data_platform/orchestration/factor_scheduler.py`](data_platform/orchestration/factor_scheduler.py)                           |
| Feature-store reference           | [`data_platform/feature_store/reference_pipeline.py`](data_platform/feature_store/reference_pipeline.py)                       |
| Hot-path compiled projections     | [`data_platform/hot_path/_projections.py`](data_platform/hot_path/_projections.py)                                             |

---

## Runtime Output

Examples may create local outputs through repo-owned commands. Those outputs must be routed to the
root `build/` homes: `build/runtime/work/` for working state and local data, `build/artifacts/` for
built artifacts, and `build/evidence/` for reports. [`examples/`](.) must not contain tracked
runtime state.

[implementation-example-catalog]: example_catalog.py
