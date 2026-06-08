# di-effect Examples Index

Use this index to resolve an example subject to its canonical public entrypoint. The directory
contract is the first boundary: choose a top-level subject, then a leaf, then a public module.
Private `_...` paths are implementation support for those modules, not separate example families.
The executable workflow inventory is owned by [`example_catalog.py`][ref-1].

## Top-Level Subjects

| Subject                | Directory                          | Scope                                                                                                                 |
| ---------------------- | ---------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Core contracts         | [`core/`](core/)                   | Dependency injection, `Result`, `Effect`, computation wrappers, provider patterns, and markers.                       |
| Pipeline DSL           | [`pipeline_dsl/`](pipeline_dsl/)   | Declarative pipeline construction, step composition, validation, and Spec/Plan/Runner examples.                       |
| Data platform          | [`data_platform/`](data_platform/) | Current LTS pipeline lowering, transition packs, compiled orchestration, projection bundles, and local evidence refs. |
| Shared runtime helpers | [`_runtime/`](_runtime/)           | Cross-example helper code only; no standalone examples.                                                               |

Generated output, snapshots, reports, caches, and local data belong under the repository root
`var/`, never under [`examples/`](./).

---

## Public Catalog Projection

This generated projection is derived from `EXAMPLE_CATALOG`. Update the catalog owner first, then
refresh this block.

<!-- DOC-AUTO: examples_public_catalog:start -->

| Subject         | Leaf                   | File                                                                                                       | Module                                                     | Proof         | Workflow               | Boundary                                                       |
| --------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | ------------- | ---------------------- | -------------------------------------------------------------- |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py)             | `examples.core.dependency_injection.injector_basics`       | `exit-code`   | default                | core dependency registration and resolution                    |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_dependencies.py`](core/dependency_injection/injector_dependencies.py) | `examples.core.dependency_injection.injector_dependencies` | `exit-code`   | focused                | core dependency graph wiring                                   |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_providers.py`](core/dependency_injection/injector_providers.py)       | `examples.core.dependency_injection.injector_providers`    | `exit-code`   | default                | core factory-backed dependency providers                       |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_scopes.py`](core/dependency_injection/injector_scopes.py)             | `examples.core.dependency_injection.injector_scopes`       | `exit-code`   | focused                | core dependency lifetime scopes                                |
| `core`          | `dependency_injection` | [`core/dependency_injection/injector_async.py`](core/dependency_injection/injector_async.py)               | `examples.core.dependency_injection.injector_async`        | `exit-code`   | default                | core async dependency resolution                               |
| `core`          | `results`              | [`core/results/result_basics.py`](core/results/result_basics.py)                                           | `examples.core.results.result_basics`                      | `exit-code`   | focused                | core Result values for expected errors                         |
| `core`          | `results`              | [`core/results/result_patterns.py`](core/results/result_patterns.py)                                       | `examples.core.results.result_patterns`                    | `exit-code`   | focused                | core Result composition patterns                               |
| `core`          | `effects`              | [`core/effects/effect_basics.py`](core/effects/effect_basics.py)                                           | `examples.core.effects.effect_basics`                      | `exit-code`   | focused                | core contextual Effect execution                               |
| `core`          | `effects`              | [`core/effects/effect_patterns.py`](core/effects/effect_patterns.py)                                       | `examples.core.effects.effect_patterns`                    | `exit-code`   | focused                | core Effect composition patterns                               |
| `core`          | `effects`              | [`core/effects/computation_basics.py`](core/effects/computation_basics.py)                                 | `examples.core.effects.computation_basics`                 | `exit-code`   | focused                | core computation wrapper behavior                              |
| `core`          | `advanced`             | [`core/advanced/factory.py`](core/advanced/factory.py)                                                     | `examples.core.advanced.factory`                           | `exit-code`   | focused                | core service factory contracts                                 |
| `core`          | `advanced`             | [`core/advanced/markers.py`](core/advanced/markers.py)                                                     | `examples.core.advanced.markers`                           | `exit-code`   | focused                | core injection marker variants                                 |
| `core`          | `advanced`             | [`core/advanced/lazy_dependencies.py`](core/advanced/lazy_dependencies.py)                                 | `examples.core.advanced.lazy_dependencies`                 | `exit-code`   | focused                | core lazy dependency references                                |
| `pipeline_dsl`  | `authoring`            | [`pipeline_dsl/pipeline_hello_world.py`](pipeline_dsl/pipeline_hello_world.py)                             | `examples.pipeline_dsl.pipeline_hello_world`               | `exit-code`   | default                | minimal PipelineSpec authoring                                 |
| `pipeline_dsl`  | `authoring`            | [`pipeline_dsl/pipeline.py`](pipeline_dsl/pipeline.py)                                                     | `examples.pipeline_dsl.pipeline`                           | `exit-code`   | focused                | pipeline graph export and validation                           |
| `pipeline_dsl`  | `authoring`            | [`pipeline_dsl/pipeline_steps.py`](pipeline_dsl/pipeline_steps.py)                                         | `examples.pipeline_dsl.pipeline_steps`                     | `exit-code`   | focused                | pipeline step decorator patterns                               |
| `pipeline_dsl`  | `runtime`              | [`pipeline_dsl/spec_plan_runner.py`](pipeline_dsl/spec_plan_runner.py)                                     | `examples.pipeline_dsl.spec_plan_runner`                   | `exit-code`   | focused                | Spec, Plan, and Runner boundary                                |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/database.py`](data_platform/ingestion/connectors/database.py)         | `examples.data_platform.ingestion.connectors.database`     | `payload`     | data-platform          | database connector factory payloads                            |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/dataframe.py`](data_platform/ingestion/connectors/dataframe.py)       | `examples.data_platform.ingestion.connectors.dataframe`    | `payload`     | default, data-platform | DataFrame connector payloads                                   |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/rdbms.py`](data_platform/ingestion/connectors/rdbms.py)               | `examples.data_platform.ingestion.connectors.rdbms`        | `payload`     | default, data-platform | RDBMS ingestion pipeline payloads                              |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/redis.py`](data_platform/ingestion/connectors/redis.py)               | `examples.data_platform.ingestion.connectors.redis`        | `payload`     | data-platform          | Redis snapshot ingestion payloads                              |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/connectors/dolphindb.py`](data_platform/ingestion/connectors/dolphindb.py)       | `examples.data_platform.ingestion.connectors.dolphindb`    | `payload`     | data-platform          | DolphinDB time-series ingestion payloads                       |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/storage/hybrid.py`](data_platform/ingestion/storage/hybrid.py)                   | `examples.data_platform.ingestion.storage.hybrid`          | `payload`     | data-platform          | hybrid object-store and database storage payloads              |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/storage/memmap.py`](data_platform/ingestion/storage/memmap.py)                   | `examples.data_platform.ingestion.storage.memmap`          | `payload`     | data-platform          | memory-map storage payloads                                    |
| `data_platform` | `ingestion`            | [`data_platform/ingestion/storage/object_store.py`](data_platform/ingestion/storage/object_store.py)       | `examples.data_platform.ingestion.storage.object_store`    | `payload`     | data-platform          | object-store ingestion payloads                                |
| `data_platform` | `cdc_pit`              | [`data_platform/cdc_pit/cdc_to_pit.py`](data_platform/cdc_pit/cdc_to_pit.py)                               | `examples.data_platform.cdc_pit.cdc_to_pit`                | `payload`     | data-platform          | CDC event handling and point-in-time state payloads            |
| `data_platform` | `cdc_pit`              | [`data_platform/cdc_pit/binlog_realtime.py`](data_platform/cdc_pit/binlog_realtime.py)                     | `examples.data_platform.cdc_pit.binlog_realtime`           | `payload`     | data-platform          | binlog-style CDC payloads                                      |
| `data_platform` | `fusion`               | [`data_platform/fusion/multi_source_fusion.py`](data_platform/fusion/multi_source_fusion.py)               | `examples.data_platform.fusion.multi_source_fusion`        | `payload`     | data-platform          | multi-source fusion payloads                                   |
| `data_platform` | `fusion`               | [`data_platform/fusion/multi_source_pit.py`](data_platform/fusion/multi_source_pit.py)                     | `examples.data_platform.fusion.multi_source_pit`           | `payload`     | data-platform          | multi-source PIT alignment payloads                            |
| `data_platform` | `fusion`               | [`data_platform/fusion/multi_sink.py`](data_platform/fusion/multi_sink.py)                                 | `examples.data_platform.fusion.multi_sink`                 | `payload`     | data-platform          | multi-sink fanout payloads                                     |
| `data_platform` | `quant`                | [`data_platform/quant/fundamental_pit.py`](data_platform/quant/fundamental_pit.py)                         | `examples.data_platform.quant.fundamental_pit`             | `payload`     | data-platform          | fundamental PIT and factor payloads                            |
| `data_platform` | `quant`                | [`data_platform/quant/minute_bars.py`](data_platform/quant/minute_bars.py)                                 | `examples.data_platform.quant.minute_bars`                 | `payload`     | data-platform          | minute-bar feature payloads                                    |
| `data_platform` | `quant`                | [`data_platform/quant/tick_snapshot.py`](data_platform/quant/tick_snapshot.py)                             | `examples.data_platform.quant.tick_snapshot`               | `payload`     | data-platform          | tick snapshot feature payloads                                 |
| `data_platform` | `governance`           | [`data_platform/governance/quality_lineage.py`](data_platform/governance/quality_lineage.py)               | `examples.data_platform.governance.quality_lineage`        | `payload`     | data-platform          | quality and lineage payloads                                   |
| `data_platform` | `governance`           | [`data_platform/governance/datahub_integration.py`](data_platform/governance/datahub_integration.py)       | `examples.data_platform.governance.datahub_integration`    | `payload`     | data-platform          | catalog metadata payload emission without portal support claim |
| `data_platform` | `governance`           | [`data_platform/governance/catalog_access.py`](data_platform/governance/catalog_access.py)                 | `examples.data_platform.governance.catalog_access`         | `payload`     | data-platform          | catalog governance payloads                                    |
| `data_platform` | `governance`           | [`data_platform/governance/compliance.py`](data_platform/governance/compliance.py)                         | `examples.data_platform.governance.compliance`             | `payload`     | data-platform          | compliance guardrail payloads                                  |
| `data_platform` | `observability`        | [`data_platform/observability/pipeline_monitoring.py`](data_platform/observability/pipeline_monitoring.py) | `examples.data_platform.observability.pipeline_monitoring` | `payload`     | data-platform          | pipeline monitoring payloads                                   |
| `data_platform` | `observability`        | [`data_platform/observability/hot_path_health.py`](data_platform/observability/hot_path_health.py)         | `examples.data_platform.observability.hot_path_health`     | `payload`     | data-platform          | hot-path health payloads                                       |
| `data_platform` | `streaming`            | [`data_platform/streaming/micro_batch.py`](data_platform/streaming/micro_batch.py)                         | `examples.data_platform.streaming.micro_batch`             | `payload`     | data-platform          | micro-batch streaming payloads                                 |
| `data_platform` | `feature_store`        | [`data_platform/feature_store/reference_pipeline.py`](data_platform/feature_store/reference_pipeline.py)   | `examples.data_platform.feature_store.reference_pipeline`  | `payload`     | data-platform          | feature-store reference payloads                               |
| `data_platform` | `orchestration`        | [`data_platform/orchestration/factor_scheduler.py`](data_platform/orchestration/factor_scheduler.py)       | `examples.data_platform.orchestration.factor_scheduler`    | `exit-code`   | data-platform          | local orchestration smoke run without scheduler support claim  |
| `data_platform` | `orchestration`        | [`data_platform/orchestration/web_flask.py`](data_platform/orchestration/web_flask.py)                     | `examples.data_platform.orchestration.web_flask`           | `exit-code`   | default, data-platform | local WSGI smoke run without service-platform support claim    |
| `data_platform` | `hot_path`             | [`data_platform/hot_path/pipeline.py`](data_platform/hot_path/pipeline.py)                                 | `examples.data_platform.hot_path.pipeline`                 | `spec-source` | spec source            | hot-path spec source before provider projection                |
| `data_platform` | `quant`                | [`data_platform/quant/daily_factor_pipeline.py`](data_platform/quant/daily_factor_pipeline.py)             | `examples.data_platform.quant.daily_factor_pipeline`       | `payload`     | opt-in e2e             | opt-in e2e quant workflow requiring integration dependencies   |

<!-- /DOC-AUTO -->

---

## Notebook Catalog Projection

This generated projection is derived from `NOTEBOOK_CATALOG`. Notebook files remain interactive
references; executable authority stays with the linked Python examples.

<!-- DOC-AUTO: examples_notebook_catalog:start -->

| Subject        | Leaf                   | Notebook                                                                                                               | Executable authority                                                                           | Boundary                                                                   |
| -------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `core`         | `dependency_injection` | [`core/notebooks/quickstart/hello_di.ipynb`](core/notebooks/quickstart/hello_di.ipynb)                                 | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py) | interactive dependency injection reference without workflow proof status   |
| `core`         | `results`              | [`core/notebooks/quickstart/result_patterns.ipynb`](core/notebooks/quickstart/result_patterns.ipynb)                   | [`core/results/result_patterns.py`](core/results/result_patterns.py)                           | interactive Result reference without workflow proof status                 |
| `pipeline_dsl` | `authoring`            | [`pipeline_dsl/notebooks/quickstart/first_pipeline.ipynb`](pipeline_dsl/notebooks/quickstart/first_pipeline.ipynb)     | [`pipeline_dsl/pipeline_hello_world.py`](pipeline_dsl/pipeline_hello_world.py)                 | interactive PipelineSpec authoring reference without workflow proof status |
| `pipeline_dsl` | `runtime`              | [`pipeline_dsl/notebooks/quickstart/runtime_patterns.ipynb`](pipeline_dsl/notebooks/quickstart/runtime_patterns.ipynb) | [`pipeline_dsl/spec_plan_runner.py`](pipeline_dsl/spec_plan_runner.py)                         | interactive runtime-boundary reference without workflow proof status       |

<!-- /DOC-AUTO -->

---

## Current Support Boundary

Use [`reference.md`](reference.md) for commands. The current data-platform support lookup is the
transition pack catalog:

| Current support surface              | Lookup command                                                              |
| ------------------------------------ | --------------------------------------------------------------------------- |
| Governance observe/advise/apply pack | `di-effect repo transition packs --rail governance`                         |
| Capability packs                     | `di-effect repo transition packs --rail capability`                         |
| Capability readiness                 | `di-effect repo transition readiness --rail capability --output summary`    |
| Quant profile preset                 | `di-effect repo transition profile-template --scenario quant-data-platform` |

Provider execution, provider persistence, mutation, rollback, target data engines, target
schedulers, metadata portals, lineage systems, and model registries are not current support claims.

---

## Core Entry Points

| Area                  | Need                          | File                                                                                                       | Module                                                     |
| --------------------- | ----------------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Dependency injection  | Register and resolve values   | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py)             | `examples.core.dependency_injection.injector_basics`       |
| Dependency injection  | Wire dependency graphs        | [`core/dependency_injection/injector_dependencies.py`](core/dependency_injection/injector_dependencies.py) | `examples.core.dependency_injection.injector_dependencies` |
| Dependency injection  | Provide factory-backed values | [`core/dependency_injection/injector_providers.py`](core/dependency_injection/injector_providers.py)       | `examples.core.dependency_injection.injector_providers`    |
| Dependency injection  | Scope resolved dependencies   | [`core/dependency_injection/injector_scopes.py`](core/dependency_injection/injector_scopes.py)             | `examples.core.dependency_injection.injector_scopes`       |
| Dependency injection  | Resolve async dependencies    | [`core/dependency_injection/injector_async.py`](core/dependency_injection/injector_async.py)               | `examples.core.dependency_injection.injector_async`        |
| Results               | Model expected errors         | [`core/results/result_basics.py`](core/results/result_basics.py)                                           | `examples.core.results.result_basics`                      |
| Results               | Compose result operations     | [`core/results/result_patterns.py`](core/results/result_patterns.py)                                       | `examples.core.results.result_patterns`                    |
| Effects               | Defer contextual work         | [`core/effects/effect_basics.py`](core/effects/effect_basics.py)                                           | `examples.core.effects.effect_basics`                      |
| Effects               | Compose contextual effects    | [`core/effects/effect_patterns.py`](core/effects/effect_patterns.py)                                       | `examples.core.effects.effect_patterns`                    |
| Effects               | Wrap computations             | [`core/effects/computation_basics.py`](core/effects/computation_basics.py)                                 | `examples.core.effects.computation_basics`                 |
| Advanced contracts    | Build service factories       | [`core/advanced/factory.py`](core/advanced/factory.py)                                                     | `examples.core.advanced.factory`                           |
| Advanced contracts    | Use marker variants           | [`core/advanced/markers.py`](core/advanced/markers.py)                                                     | `examples.core.advanced.markers`                           |
| Advanced contracts    | Break dependency cycles       | [`core/advanced/lazy_dependencies.py`](core/advanced/lazy_dependencies.py)                                 | `examples.core.advanced.lazy_dependencies`                 |
| Interactive notebooks | First DI notebook             | [`core/notebooks/quickstart/hello_di.ipynb`](core/notebooks/quickstart/hello_di.ipynb)                     | n/a                                                        |
| Interactive notebooks | Result notebook patterns      | [`core/notebooks/quickstart/result_patterns.ipynb`](core/notebooks/quickstart/result_patterns.ipynb)       | n/a                                                        |

---

## Pipeline DSL Entry Points

| Need                      | File                                                                                                                   | Module                                       |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| Minimal pipeline          | [`pipeline_dsl/pipeline_hello_world.py`](pipeline_dsl/pipeline_hello_world.py)                                         | `examples.pipeline_dsl.pipeline_hello_world` |
| Pipeline graph and checks | [`pipeline_dsl/pipeline.py`](pipeline_dsl/pipeline.py)                                                                 | `examples.pipeline_dsl.pipeline`             |
| Step decorator patterns   | [`pipeline_dsl/pipeline_steps.py`](pipeline_dsl/pipeline_steps.py)                                                     | `examples.pipeline_dsl.pipeline_steps`       |
| Spec/Plan/Runner boundary | [`pipeline_dsl/spec_plan_runner.py`](pipeline_dsl/spec_plan_runner.py)                                                 | `examples.pipeline_dsl.spec_plan_runner`     |
| First pipeline notebook   | [`pipeline_dsl/notebooks/quickstart/first_pipeline.ipynb`](pipeline_dsl/notebooks/quickstart/first_pipeline.ipynb)     | n/a                                          |
| Runtime pattern notebook  | [`pipeline_dsl/notebooks/quickstart/runtime_patterns.ipynb`](pipeline_dsl/notebooks/quickstart/runtime_patterns.ipynb) | n/a                                          |

---

## Data Platform Leaves

`data_platform/` is the single data-platform owner. Leaf READMEs provide narrative context; the
tables below list public entrypoints for lookup and command selection. Private `_...` modules carry
implementation support, including compiled orchestration and projection helpers, but are not
separate example families.

| Leaf                                             | Current role                                                                                 | Public proof kind                                 |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| [`ingestion/`](data_platform/ingestion/)         | Source connectors and storage entrypoints feeding pipeline specs.                            | Payload runners.                                  |
| [`cdc_pit/`](data_platform/cdc_pit/)             | CDC event handling and point-in-time state.                                                  | Payload runners.                                  |
| [`fusion/`](data_platform/fusion/)               | Multi-source PIT alignment and multi-sink fanout.                                            | Payload runners.                                  |
| [`quant/`](data_platform/quant/)                 | Quant-like current LTS reference workflows and projection sources.                           | Payload runners plus opt-in e2e runner.           |
| [`governance/`](data_platform/governance/)       | Quality, lineage, compliance, catalog metadata, and external observe/advise profile fixture. | Payload runners plus external profile fixture.    |
| [`observability/`](data_platform/observability/) | Monitoring, watermarks, checkpoints, and health snapshots.                                   | Payload runners.                                  |
| [`orchestration/`](data_platform/orchestration/) | Service orchestration examples and compile-boundary guidance.                                | Exit-code local smoke runners.                    |
| [`streaming/`](data_platform/streaming/)         | Stream and micro-batch processing with PIT parity.                                           | Payload runner.                                   |
| [`feature_store/`](data_platform/feature_store/) | Feature-store reference pipeline and serving payloads.                                       | Payload runner.                                   |
| [`hot_path/`](data_platform/hot_path/)           | Hot-path specs compiled before provider projection bundles.                                  | Spec-source only; projection helpers are private. |

### Ingestion

| Need                       | File                                                                                                 | Module                                                  |
| -------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Database connector factory | [`data_platform/ingestion/connectors/database.py`](data_platform/ingestion/connectors/database.py)   | `examples.data_platform.ingestion.connectors.database`  |
| DataFrame connector        | [`data_platform/ingestion/connectors/dataframe.py`](data_platform/ingestion/connectors/dataframe.py) | `examples.data_platform.ingestion.connectors.dataframe` |
| RDBMS connector            | [`data_platform/ingestion/connectors/rdbms.py`](data_platform/ingestion/connectors/rdbms.py)         | `examples.data_platform.ingestion.connectors.rdbms`     |
| Redis snapshot connector   | [`data_platform/ingestion/connectors/redis.py`](data_platform/ingestion/connectors/redis.py)         | `examples.data_platform.ingestion.connectors.redis`     |
| DolphinDB connector        | [`data_platform/ingestion/connectors/dolphindb.py`](data_platform/ingestion/connectors/dolphindb.py) | `examples.data_platform.ingestion.connectors.dolphindb` |
| Hybrid storage             | [`data_platform/ingestion/storage/hybrid.py`](data_platform/ingestion/storage/hybrid.py)             | `examples.data_platform.ingestion.storage.hybrid`       |
| Memory-map storage         | [`data_platform/ingestion/storage/memmap.py`](data_platform/ingestion/storage/memmap.py)             | `examples.data_platform.ingestion.storage.memmap`       |
| Object storage             | [`data_platform/ingestion/storage/object_store.py`](data_platform/ingestion/storage/object_store.py) | `examples.data_platform.ingestion.storage.object_store` |

### CDC/PIT

| Need             | File                                                                                   | Module                                           |
| ---------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------ |
| CDC to PIT rows  | [`data_platform/cdc_pit/cdc_to_pit.py`](data_platform/cdc_pit/cdc_to_pit.py)           | `examples.data_platform.cdc_pit.cdc_to_pit`      |
| Binlog-style CDC | [`data_platform/cdc_pit/binlog_realtime.py`](data_platform/cdc_pit/binlog_realtime.py) | `examples.data_platform.cdc_pit.binlog_realtime` |

### Fusion

| Need                       | File                                                                                         | Module                                              |
| -------------------------- | -------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| Multi-source merge         | [`data_platform/fusion/multi_source_fusion.py`](data_platform/fusion/multi_source_fusion.py) | `examples.data_platform.fusion.multi_source_fusion` |
| Multi-source PIT alignment | [`data_platform/fusion/multi_source_pit.py`](data_platform/fusion/multi_source_pit.py)       | `examples.data_platform.fusion.multi_source_pit`    |
| Multi-sink fanout          | [`data_platform/fusion/multi_sink.py`](data_platform/fusion/multi_sink.py)                   | `examples.data_platform.fusion.multi_sink`          |

### Quant

| Need                  | File                                                                                           | Module                                               |
| --------------------- | ---------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| Daily factor pipeline | [`data_platform/quant/daily_factor_pipeline.py`](data_platform/quant/daily_factor_pipeline.py) | `examples.data_platform.quant.daily_factor_pipeline` |
| Fundamental PIT       | [`data_platform/quant/fundamental_pit.py`](data_platform/quant/fundamental_pit.py)             | `examples.data_platform.quant.fundamental_pit`       |
| Minute bars           | [`data_platform/quant/minute_bars.py`](data_platform/quant/minute_bars.py)                     | `examples.data_platform.quant.minute_bars`           |
| Tick snapshots        | [`data_platform/quant/tick_snapshot.py`](data_platform/quant/tick_snapshot.py)                 | `examples.data_platform.quant.tick_snapshot`         |

### Governance

| Need                      | File                                                                                                       | Module                                                  |
| ------------------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Quality and lineage       | [`data_platform/governance/quality_lineage.py`](data_platform/governance/quality_lineage.py)               | `examples.data_platform.governance.quality_lineage`     |
| Catalog metadata emission | [`data_platform/governance/datahub_integration.py`](data_platform/governance/datahub_integration.py)       | `examples.data_platform.governance.datahub_integration` |
| Catalog-backed workflow   | [`data_platform/governance/catalog_access.py`](data_platform/governance/catalog_access.py)                 | `examples.data_platform.governance.catalog_access`      |
| Compliance guardrails     | [`data_platform/governance/compliance.py`](data_platform/governance/compliance.py)                         | `examples.data_platform.governance.compliance`          |
| External runtime profile  | [`data_platform/governance/external_runtime_profile/`](data_platform/governance/external_runtime_profile/) | n/a                                                     |

### Observability

| Need                | File                                                                                                       | Module                                                     |
| ------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Pipeline monitoring | [`data_platform/observability/pipeline_monitoring.py`](data_platform/observability/pipeline_monitoring.py) | `examples.data_platform.observability.pipeline_monitoring` |
| Hot-path health     | [`data_platform/observability/hot_path_health.py`](data_platform/observability/hot_path_health.py)         | `examples.data_platform.observability.hot_path_health`     |

### Orchestration

| Need                   | File                                                                                                 | Module                                                  |
| ---------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Daily factor scheduler | [`data_platform/orchestration/factor_scheduler.py`](data_platform/orchestration/factor_scheduler.py) | `examples.data_platform.orchestration.factor_scheduler` |
| WSGI service           | [`data_platform/orchestration/web_flask.py`](data_platform/orchestration/web_flask.py)               | `examples.data_platform.orchestration.web_flask`        |

### Streaming

| Need               | File                                                                               | Module                                         |
| ------------------ | ---------------------------------------------------------------------------------- | ---------------------------------------------- |
| Micro-batch stream | [`data_platform/streaming/micro_batch.py`](data_platform/streaming/micro_batch.py) | `examples.data_platform.streaming.micro_batch` |

### Feature Store

| Need                    | File                                                                                                     | Module                                                    |
| ----------------------- | -------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| Feature-store reference | [`data_platform/feature_store/reference_pipeline.py`](data_platform/feature_store/reference_pipeline.py) | `examples.data_platform.feature_store.reference_pipeline` |

### Hot Path

| Need                    | File                                                                       | Module                                     |
| ----------------------- | -------------------------------------------------------------------------- | ------------------------------------------ |
| Hot-path reconcile spec | [`data_platform/hot_path/pipeline.py`](data_platform/hot_path/pipeline.py) | `examples.data_platform.hot_path.pipeline` |

[ref-1]: ../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_catalog.py
