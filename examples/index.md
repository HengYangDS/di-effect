# di-effect Examples Index

Use this index to find the canonical file for a subject. Paths are repository-relative under
`examples/`; dotted module names follow the same subject layout.

## Core

| Need                        | File                                                                                                       | Module                                                     |
| --------------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Dependency injection basics | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py)             | `examples.core.dependency_injection.injector_basics`       |
| Dependency graph wiring     | [`core/dependency_injection/injector_dependencies.py`](core/dependency_injection/injector_dependencies.py) | `examples.core.dependency_injection.injector_dependencies` |
| Provider factories          | [`core/dependency_injection/injector_providers.py`](core/dependency_injection/injector_providers.py)       | `examples.core.dependency_injection.injector_providers`    |
| Async resolution            | [`core/dependency_injection/injector_async.py`](core/dependency_injection/injector_async.py)               | `examples.core.dependency_injection.injector_async`        |
| Result basics               | [`core/results/result_basics.py`](core/results/result_basics.py)                                           | `examples.core.results.result_basics`                      |
| Result composition          | [`core/results/result_patterns.py`](core/results/result_patterns.py)                                       | `examples.core.results.result_patterns`                    |
| Effect basics               | [`core/effects/effect_basics.py`](core/effects/effect_basics.py)                                           | `examples.core.effects.effect_basics`                      |
| Effect composition          | [`core/effects/effect_patterns.py`](core/effects/effect_patterns.py)                                       | `examples.core.effects.effect_patterns`                    |
| Marker variants             | [`core/advanced/markers.py`](core/advanced/markers.py)                                                     | `examples.core.advanced.markers`                           |
| Lazy dependencies           | [`core/advanced/lazy_dependencies.py`](core/advanced/lazy_dependencies.py)                                 | `examples.core.advanced.lazy_dependencies`                 |

## Pipeline DSL

| Need                      | File                                                                           | Module                                       |
| ------------------------- | ------------------------------------------------------------------------------ | -------------------------------------------- |
| Minimal pipeline          | [`pipeline_dsl/pipeline_hello_world.py`](pipeline_dsl/pipeline_hello_world.py) | `examples.pipeline_dsl.pipeline_hello_world` |
| Pipeline graph and checks | [`pipeline_dsl/pipeline.py`](pipeline_dsl/pipeline.py)                         | `examples.pipeline_dsl.pipeline`             |
| Step decorator patterns   | [`pipeline_dsl/pipeline_steps.py`](pipeline_dsl/pipeline_steps.py)             | `examples.pipeline_dsl.pipeline_steps`       |
| Spec/Plan/Runner          | [`pipeline_dsl/spec_plan_runner.py`](pipeline_dsl/spec_plan_runner.py)         | `examples.pipeline_dsl.spec_plan_runner`     |
| Pipeline notebooks        | [`pipeline_dsl/notebooks/`](pipeline_dsl/notebooks/)                           | n/a                                          |

## Data Platform

| Need                       | File                                                                                                       | Module                                                     |
| -------------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Database connector factory | [`data_platform/ingestion/connectors/database.py`](data_platform/ingestion/connectors/database.py)         | `examples.data_platform.ingestion.connectors.database`     |
| RDBMS connector            | [`data_platform/ingestion/connectors/rdbms.py`](data_platform/ingestion/connectors/rdbms.py)               | `examples.data_platform.ingestion.connectors.rdbms`        |
| Redis snapshot connector   | [`data_platform/ingestion/connectors/redis.py`](data_platform/ingestion/connectors/redis.py)               | `examples.data_platform.ingestion.connectors.redis`        |
| DolphinDB connector        | [`data_platform/ingestion/connectors/dolphindb.py`](data_platform/ingestion/connectors/dolphindb.py)       | `examples.data_platform.ingestion.connectors.dolphindb`    |
| Hybrid storage             | [`data_platform/ingestion/storage/hybrid.py`](data_platform/ingestion/storage/hybrid.py)                   | `examples.data_platform.ingestion.storage.hybrid`          |
| CDC to PIT                 | [`data_platform/cdc_pit/cdc_to_pit.py`](data_platform/cdc_pit/cdc_to_pit.py)                               | `examples.data_platform.cdc_pit.cdc_to_pit`                |
| Binlog CDC                 | [`data_platform/cdc_pit/binlog_realtime.py`](data_platform/cdc_pit/binlog_realtime.py)                     | `examples.data_platform.cdc_pit.binlog_realtime`           |
| Multi-source fusion        | [`data_platform/fusion/multi_source_fusion.py`](data_platform/fusion/multi_source_fusion.py)               | `examples.data_platform.fusion.multi_source_fusion`        |
| Multi-sink fanout          | [`data_platform/fusion/multi_sink.py`](data_platform/fusion/multi_sink.py)                                 | `examples.data_platform.fusion.multi_sink`                 |
| Daily factor pipeline      | [`data_platform/quant/daily_factor_pipeline.py`](data_platform/quant/daily_factor_pipeline.py)             | `examples.data_platform.quant.daily_factor_pipeline`       |
| Fundamental PIT            | [`data_platform/quant/fundamental_pit.py`](data_platform/quant/fundamental_pit.py)                         | `examples.data_platform.quant.fundamental_pit`             |
| Minute bars                | [`data_platform/quant/minute_bars.py`](data_platform/quant/minute_bars.py)                                 | `examples.data_platform.quant.minute_bars`                 |
| Tick snapshots             | [`data_platform/quant/tick_snapshot.py`](data_platform/quant/tick_snapshot.py)                             | `examples.data_platform.quant.tick_snapshot`               |
| Quality and lineage        | [`data_platform/governance/quality_lineage.py`](data_platform/governance/quality_lineage.py)               | `examples.data_platform.governance.quality_lineage`        |
| Catalog access             | [`data_platform/governance/catalog_access.py`](data_platform/governance/catalog_access.py)                 | `examples.data_platform.governance.catalog_access`         |
| Compliance                 | [`data_platform/governance/compliance.py`](data_platform/governance/compliance.py)                         | `examples.data_platform.governance.compliance`             |
| Pipeline monitoring        | [`data_platform/observability/pipeline_monitoring.py`](data_platform/observability/pipeline_monitoring.py) | `examples.data_platform.observability.pipeline_monitoring` |
| Hot-path health            | [`data_platform/observability/hot_path_health.py`](data_platform/observability/hot_path_health.py)         | `examples.data_platform.observability.hot_path_health`     |
| Factor scheduler           | [`data_platform/orchestration/factor_scheduler.py`](data_platform/orchestration/factor_scheduler.py)       | `examples.data_platform.orchestration.factor_scheduler`    |
| WSGI service               | [`data_platform/orchestration/web_flask.py`](data_platform/orchestration/web_flask.py)                     | `examples.data_platform.orchestration.web_flask`           |
| Micro-batch stream         | [`data_platform/streaming/micro_batch.py`](data_platform/streaming/micro_batch.py)                         | `examples.data_platform.streaming.micro_batch`             |
| Feature-store pipeline     | [`data_platform/feature_store/reference_pipeline.py`](data_platform/feature_store/reference_pipeline.py)   | `examples.data_platform.feature_store.reference_pipeline`  |
| Hot-path pipeline          | [`data_platform/hot_path/pipeline.py`](data_platform/hot_path/pipeline.py)                                 | `examples.data_platform.hot_path.pipeline`                 |
