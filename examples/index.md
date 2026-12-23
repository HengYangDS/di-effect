# di-effect Examples Index

Use this index to resolve an example subject to its canonical public entrypoint. The directory
contract is the first boundary: choose a top-level subject, then a leaf, then a public module.
Private `_...` paths are implementation support for those modules, not separate example families.
The executable workflow inventory is owned by
[`example_catalog.py`][implementation-example-catalog].

## Top-Level Subjects

| Subject                | Directory                         | Scope                                                                                                |
| ---------------------- | --------------------------------- | ---------------------------------------------------------------------------------------------------- |
| Core contracts         | [`core/`](core)                   | Dependency injection, `Result`, `Effect`, computation wrappers, provider patterns, and markers.      |
| Pipeline DSL           | [`pipeline_dsl/`](pipeline_dsl)   | Declarative pipeline construction, step composition, validation, and Spec/Plan/Runner examples.      |
| Data platform          | [`data_platform/`](data_platform) | Current LTS pipeline lowering, compiled orchestration, projection bundles, and stack code locations. |
| Shared runtime helpers | [`_runtime/`](_runtime)           | Cross-example helper code only; no standalone examples.                                              |

Generated output, reports, caches, and local data belong under the repository root `build/`, never
under [`examples/`](.).

---

## Public Catalog Projection

This generated projection is derived from `EXAMPLE_CATALOG`. Update the catalog owner first, then
refresh this block.

<!-- DOC-AUTO: examples_public_catalog:start -->

| Subject         | Leaf                   | File                                                                                                       | Module                                                     | Proof         | Workflow               | Boundary                                                      |
| --------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | ------------- | ---------------------- | ------------------------------------------------------------- |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py)             | `examples.core.dependency_injection.injector_basics`       | `exit-code`   | default                | core dependency registration and resolution                   |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_dependencies.py`](core/dependency_injection/injector_dependencies.py) | `examples.core.dependency_injection.injector_dependencies` | `exit-code`   | focused                | core dependency graph wiring                                  |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_providers.py`](core/dependency_injection/injector_providers.py)       | `examples.core.dependency_injection.injector_providers`    | `exit-code`   | default                | core factory-backed dependency providers                      |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_scopes.py`](core/dependency_injection/injector_scopes.py)             | `examples.core.dependency_injection.injector_scopes`       | `exit-code`   | focused                | core dependency lifetime scopes                               |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_async.py`](core/dependency_injection/injector_async.py)               | `examples.core.dependency_injection.injector_async`        | `exit-code`   | default                | core async dependency resolution                              |
| `core`          | `results`              | [`core/results/result_basics.py`](core/results/result_basics.py)                                           | `examples.core.results.result_basics`                      | `exit-code`   | focused                | core Result values for expected errors                        |
| `core`          | `results`              | [`core/results/result_patterns.py`](core/results/result_patterns.py)                                       | `examples.core.results.result_patterns`                    | `exit-code`   | focused                | core Result composition patterns                              |
| `core`          | `effects`              | [`core/effects/effect_basics.py`](core/effects/effect_basics.py)                                           | `examples.core.effects.effect_basics`                      | `exit-code`   | focused                | core contextual Effect execution                              |
| `core`          | `effects`              | [`core/effects/effect_patterns.py`](core/effects/effect_patterns.py)                                       | `examples.core.effects.effect_patterns`                    | `exit-code`   | focused                | core Effect composition patterns                              |
| `core`          | `effects`              | [`core/effects/computation_basics.py`](core/effects/computation_basics.py)                                 | `examples.core.effects.computation_basics`                 | `exit-code`   | focused                | core computation wrapper behavior                             |
| `core`          | `advanced`             | [`core/advanced/factory.py`](core/advanced/factory.py)                                                     | `examples.core.advanced.factory`                           | `exit-code`   | focused                | core service factory contracts                                |
| `core`          | `advanced`             | [`core/advanced/markers.py`](core/advanced/markers.py)                                                     | `examples.core.advanced.markers`                           | `exit-code`   | focused                | core injection marker variants                                |
| `core`          | `advanced`             | [`core/advanced/lazy_dependencies.py`](core/advanced/lazy_dependencies.py)                                 | `examples.core.advanced.lazy_dependencies`                 | `exit-code`   | focused                | core lazy dependency references                               |
| `pipeline_dsl`  | `authoring`            | [`pipeline_dsl/pipeline_hello_world.py`](pipeline_dsl/pipeline_hello_world.py)                             | `examples.pipeline_dsl.pipeline_hello_world`               | `exit-code`   | default                | minimal PipelineSpec authoring                                |
| `pipeline_dsl`  | `authoring`            | [`pipeline_dsl/pipeline.py`](pipeline_dsl/pipeline.py)                                                     | `examples.pipeline_dsl.pipeline`                           | `exit-code`   | focused                | pipeline graph export and validation                          |
| `pipeline_dsl`  | `authoring`            | [`pipeline_dsl/pipeline_steps.py`](pipeline_dsl/pipeline_steps.py)                                         | `examples.pipeline_dsl.pipeline_steps`                     | `exit-code`   | focused                | pipeline step decorator patterns                              |
| `pipeline_dsl`  | `runtime`              | [`pipeline_dsl/spec_plan_runner.py`](pipeline_dsl/spec_plan_runner.py)                                     | `examples.pipeline_dsl.spec_plan_runner`                   | `exit-code`   | focused                | Spec, Plan, and Runner boundary                               |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/database.py`](data_platform/ingestion/connectors/database.py)         | `examples.data_platform.ingestion.connectors.database`     | `payload`     | data-platform          | database connector factory payloads                           |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/dataframe.py`](data_platform/ingestion/connectors/dataframe.py)       | `examples.data_platform.ingestion.connectors.dataframe`    | `payload`     | default, data-platform | DataFrame connector payloads                                  |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/rdbms.py`](data_platform/ingestion/connectors/rdbms.py)               | `examples.data_platform.ingestion.connectors.rdbms`        | `payload`     | default, data-platform | RDBMS ingestion pipeline payloads                             |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/redis.py`](data_platform/ingestion/connectors/redis.py)               | `examples.data_platform.ingestion.connectors.redis`        | `payload`     | data-platform          | Redis snapshot ingestion payloads                             |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/dolphindb.py`](data_platform/ingestion/connectors/dolphindb.py)       | `examples.data_platform.ingestion.connectors.dolphindb`    | `payload`     | data-platform          | DolphinDB time-series ingestion payloads                      |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/storage/hybrid.py`](data_platform/ingestion/storage/hybrid.py)                   | `examples.data_platform.ingestion.storage.hybrid`          | `payload`     | data-platform          | hybrid object-store and database storage payloads             |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/storage/memmap.py`](data_platform/ingestion/storage/memmap.py)                   | `examples.data_platform.ingestion.storage.memmap`          | `payload`     | data-platform          | memory-map storage payloads                                   |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/storage/object_store.py`](data_platform/ingestion/storage/object_store.py)       | `examples.data_platform.ingestion.storage.object_store`    | `payload`     | data-platform          | object-store ingestion payloads                               |
| `data_platform` | `cdc_pit`              | [`data_platform/cdc_pit/cdc_to_pit.py`](data_platform/cdc_pit/cdc_to_pit.py)                               | `examples.data_platform.cdc_pit.cdc_to_pit`                | `payload`     | data-platform          | CDC event handling and point-in-time state payloads           |
| `data_platform` | `cdc_pit`              | [`data_platform/cdc_pit/binlog_realtime.py`](data_platform/cdc_pit/binlog_realtime.py)                     | `examples.data_platform.cdc_pit.binlog_realtime`           | `payload`     | data-platform          | binlog-style CDC payloads                                     |
| `data_platform` | `fusion`               | [`data_platform/fusion/multi_source_fusion.py`](data_platform/fusion/multi_source_fusion.py)               | `examples.data_platform.fusion.multi_source_fusion`        | `payload`     | data-platform          | multi-source fusion payloads                                  |
| `data_platform` | `fusion`               | [`data_platform/fusion/multi_source_pit.py`](data_platform/fusion/multi_source_pit.py)                     | `examples.data_platform.fusion.multi_source_pit`           | `payload`     | data-platform          | multi-source PIT alignment payloads                           |
| `data_platform` | `fusion`               | [`data_platform/fusion/multi_sink.py`](data_platform/fusion/multi_sink.py)                                 | `examples.data_platform.fusion.multi_sink`                 | `payload`     | data-platform          | multi-sink fanout payloads                                    |
| `data_platform` | `quant`                | [`data_platform/quant/fundamental_pit.py`](data_platform/quant/fundamental_pit.py)                         | `examples.data_platform.quant.fundamental_pit`             | `payload`     | data-platform          | fundamental PIT and factor payloads                           |
| `data_platform` | `quant`                | [`data_platform/quant/minute_bars.py`](data_platform/quant/minute_bars.py)                                 | `examples.data_platform.quant.minute_bars`                 | `payload`     | data-platform          | minute-bar feature payloads                                   |
| `data_platform` | `quant`                | [`data_platform/quant/tick_snapshot.py`](data_platform/quant/tick_snapshot.py)                             | `examples.data_platform.quant.tick_snapshot`               | `payload`     | data-platform          | tick snapshot feature payloads                                |
| `data_platform` | `quant`                | [`data_platform/quant/daily_two_source.py`](data_platform/quant/daily_two_source.py)                       | `examples.data_platform.quant.daily_two_source`            | `payload`     | data-platform          | daily two-source compare, correction and gate payloads        |
| `data_platform` | `governance`           | [`data_platform/governance/quality_lineage.py`](data_platform/governance/quality_lineage.py)               | `examples.data_platform.governance.quality_lineage`        | `payload`     | data-platform          | quality and lineage payloads                                  |
| `data_platform` | `governance`           | [`data_platform/governance/catalog_governance.py`](data_platform/governance/catalog_governance.py)         | `examples.data_platform.governance.catalog_governance`     | `payload`     | data-platform          | catalog governance payloads                                   |
| `data_platform` | `governance`           | [`data_platform/governance/compliance.py`](data_platform/governance/compliance.py)                         | `examples.data_platform.governance.compliance`             | `payload`     | data-platform          | compliance guardrail payloads                                 |
| `data_platform` | `observability`        | [`data_platform/observability/pipeline_monitoring.py`](data_platform/observability/pipeline_monitoring.py) | `examples.data_platform.observability.pipeline_monitoring` | `payload`     | data-platform          | pipeline monitoring payloads                                  |
| `data_platform` | `observability`        | [`data_platform/observability/hot_path_health.py`](data_platform/observability/hot_path_health.py)         | `examples.data_platform.observability.hot_path_health`     | `payload`     | data-platform          | hot-path health payloads                                      |
| `data_platform` | `streaming`            | [`data_platform/streaming/micro_batch.py`](data_platform/streaming/micro_batch.py)                         | `examples.data_platform.streaming.micro_batch`             | `payload`     | data-platform          | micro-batch streaming payloads                                |
| `data_platform` | `feature_store`        | [`data_platform/feature_store/reference_pipeline.py`](data_platform/feature_store/reference_pipeline.py)   | `examples.data_platform.feature_store.reference_pipeline`  | `payload`     | data-platform          | feature-store reference payloads                              |
| `data_platform` | `orchestration`        | [`data_platform/orchestration/factor_scheduler.py`](data_platform/orchestration/factor_scheduler.py)       | `examples.data_platform.orchestration.factor_scheduler`    | `exit-code`   | data-platform          | local orchestration smoke run without scheduler support claim |
| `data_platform` | `orchestration`        | [`data_platform/orchestration/web_flask.py`](data_platform/orchestration/web_flask.py)                     | `examples.data_platform.orchestration.web_flask`           | `exit-code`   | default, data-platform | local WSGI smoke run without service-platform support claim   |
| `data_platform` | `hot_path`             | [`data_platform/hot_path/pipeline.py`](data_platform/hot_path/pipeline.py)                                 | `examples.data_platform.hot_path.pipeline`                 | `spec-source` | spec source            | hot-path spec source before provider projection               |
| `data_platform` | `archive`              | [`data_platform/archive/pipeline.py`](data_platform/archive/pipeline.py)                                   | `examples.data_platform.archive.pipeline`                  | `spec-source` | spec source            | archive reconcile spec before Dagster projection              |
| `data_platform` | `lakehouse`            | [`data_platform/lakehouse/pipeline.py`](data_platform/lakehouse/pipeline.py)                               | `examples.data_platform.lakehouse.pipeline`                | `spec-source` | spec source            | lakehouse curated export spec before Dagster projection       |
| `data_platform` | `research`             | [`data_platform/research/pipeline.py`](data_platform/research/pipeline.py)                                 | `examples.data_platform.research.pipeline`                 | `spec-source` | spec source            | research bar factors spec before Dagster projection           |
| `data_platform` | `compare`              | [`data_platform/compare/pipeline.py`](data_platform/compare/pipeline.py)                                   | `examples.data_platform.compare.pipeline`                  | `spec-source` | spec source            | daily two-source compare spec before Dagster projection       |
| `data_platform` | `quant`                | [`data_platform/quant/daily_factor_pipeline.py`](data_platform/quant/daily_factor_pipeline.py)             | `examples.data_platform.quant.daily_factor_pipeline`       | `payload`     | opt-in e2e             | opt-in e2e quant workflow requiring integration dependencies  |

<!-- /DOC-AUTO -->

---

## Notebook Catalog Projection

This generated projection is derived from `NOTEBOOK_CATALOG`. Notebook files remain interactive
references; executable authority stays with the linked Python examples.

<!-- DOC-AUTO: examples_notebook_catalog:start -->

| Subject        | Leaf                   | Notebook                                                                                                               | Executable authority                                                                           | Boundary                                                                   |
| -------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `core`         | `dependency_injection` | [`core/notebooks/quickstart/hello-di.ipynb`](core/notebooks/quickstart/hello-di.ipynb)                                 | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py) | interactive dependency injection reference without workflow proof status   |
| `core`         | `results`              | [`core/notebooks/quickstart/result-patterns.ipynb`](core/notebooks/quickstart/result-patterns.ipynb)                   | [`core/results/result_patterns.py`](core/results/result_patterns.py)                           | interactive Result reference without workflow proof status                 |
| `pipeline_dsl` | `authoring`            | [`pipeline_dsl/notebooks/quickstart/first-pipeline.ipynb`](pipeline_dsl/notebooks/quickstart/first-pipeline.ipynb)     | [`pipeline_dsl/pipeline_hello_world.py`](pipeline_dsl/pipeline_hello_world.py)                 | interactive PipelineSpec authoring reference without workflow proof status |
| `pipeline_dsl` | `runtime`              | [`pipeline_dsl/notebooks/quickstart/runtime-patterns.ipynb`](pipeline_dsl/notebooks/quickstart/runtime-patterns.ipynb) | [`pipeline_dsl/spec_plan_runner.py`](pipeline_dsl/spec_plan_runner.py)                         | interactive runtime-boundary reference without workflow proof status       |

<!-- /DOC-AUTO -->

---

## Current Support Boundary

Use [`reference.md`](reference.md) for commands. Current data-platform support is what the catalog
lists: the compiled orchestration source, its provider projection bundles, and the stack code
locations under `data_platform/stacks/` that load them.

Provider execution, provider persistence, mutation, rollback, target data engines, target
schedulers, metadata portals, lineage systems, and model registries are not current support claims.

---

## Lookup Rules

- Use the public catalog projection above for exact public Python example paths, modules, proof
  kinds, workflow lanes, and support boundaries.
- Use the notebook catalog projection above for interactive notebooks and their executable
  authorities.
- Use leaf README files for narrative context only; do not add a second public entrypoint table to
  this index.
- Update [`example_catalog.py`][implementation-example-catalog] first when a public path, proof
  kind, workflow lane, or notebook authority changes, then refresh docs auto-blocks.

[implementation-example-catalog]: example_catalog.py
