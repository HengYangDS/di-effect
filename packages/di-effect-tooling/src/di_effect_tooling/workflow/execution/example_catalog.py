"""Canonical repository examples catalog.

Responsibility:
    Own workflow example path selection and proof-kind classification.
Usage:
    Import constants from workflow controls and tests.
Boundary:
    No example behavior or proof content.
"""

# ============================================================================
# Types and Constants
# ============================================================================

CORE_EXAMPLE_PATHS = (
    'examples/core/dependency_injection/injector_basics.py',
    'examples/core/dependency_injection/injector_dependencies.py',
    'examples/core/dependency_injection/injector_providers.py',
    'examples/core/dependency_injection/injector_scopes.py',
    'examples/core/dependency_injection/injector_async.py',
    'examples/core/results/result_basics.py',
    'examples/core/results/result_patterns.py',
    'examples/core/effects/effect_basics.py',
    'examples/core/effects/effect_patterns.py',
    'examples/core/effects/computation_basics.py',
    'examples/core/advanced/factory.py',
    'examples/core/advanced/markers.py',
    'examples/core/advanced/lazy_dependencies.py',
)

CORE_EXIT_CODE_EXAMPLE_PATHS = CORE_EXAMPLE_PATHS

PIPELINE_DSL_EXAMPLE_PATHS = (
    'examples/pipeline_dsl/pipeline_hello_world.py',
    'examples/pipeline_dsl/pipeline.py',
    'examples/pipeline_dsl/pipeline_steps.py',
    'examples/pipeline_dsl/spec_plan_runner.py',
)

PIPELINE_DSL_EXIT_CODE_EXAMPLE_PATHS = PIPELINE_DSL_EXAMPLE_PATHS

DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS = (
    'examples/data_platform/ingestion/connectors/database.py',
    'examples/data_platform/ingestion/connectors/dataframe.py',
    'examples/data_platform/ingestion/connectors/rdbms.py',
    'examples/data_platform/ingestion/connectors/redis.py',
    'examples/data_platform/ingestion/connectors/dolphindb.py',
    'examples/data_platform/ingestion/storage/hybrid.py',
    'examples/data_platform/ingestion/storage/memmap.py',
    'examples/data_platform/ingestion/storage/object_store.py',
    'examples/data_platform/cdc_pit/cdc_to_pit.py',
    'examples/data_platform/cdc_pit/binlog_realtime.py',
    'examples/data_platform/fusion/multi_source_fusion.py',
    'examples/data_platform/fusion/multi_source_pit.py',
    'examples/data_platform/fusion/multi_sink.py',
    'examples/data_platform/quant/fundamental_pit.py',
    'examples/data_platform/quant/minute_bars.py',
    'examples/data_platform/quant/tick_snapshot.py',
    'examples/data_platform/governance/quality_lineage.py',
    'examples/data_platform/governance/datahub_integration.py',
    'examples/data_platform/governance/catalog_access.py',
    'examples/data_platform/governance/compliance.py',
    'examples/data_platform/observability/pipeline_monitoring.py',
    'examples/data_platform/observability/hot_path_health.py',
    'examples/data_platform/streaming/micro_batch.py',
    'examples/data_platform/feature_store/reference_pipeline.py',
)

DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS = (
    'examples/data_platform/orchestration/factor_scheduler.py',
    'examples/data_platform/orchestration/web_flask.py',
)

DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS = (
    *DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS,
    *DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS,
)

DATA_PLATFORM_SPEC_SOURCE_PATHS = ('examples/data_platform/hot_path/pipeline.py',)

DATA_PLATFORM_E2E_EXAMPLE_PATH = 'examples/data_platform/quant/daily_factor_pipeline.py'

PUBLIC_PAYLOAD_EXAMPLE_PATHS = (
    *DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS,
    DATA_PLATFORM_E2E_EXAMPLE_PATH,
)

PUBLIC_EXIT_CODE_EXAMPLE_PATHS = (
    *CORE_EXIT_CODE_EXAMPLE_PATHS,
    *PIPELINE_DSL_EXIT_CODE_EXAMPLE_PATHS,
    *DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS,
)

PUBLIC_SPEC_SOURCE_PATHS = DATA_PLATFORM_SPEC_SOURCE_PATHS

DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS = (
    *DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS,
    DATA_PLATFORM_E2E_EXAMPLE_PATH,
    *DATA_PLATFORM_SPEC_SOURCE_PATHS,
)

PUBLIC_EXAMPLE_PATHS = (
    *CORE_EXAMPLE_PATHS,
    *PIPELINE_DSL_EXAMPLE_PATHS,
    *DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS,
)

DEFAULT_EXAMPLE_PATHS = (
    'examples/core/dependency_injection/injector_basics.py',
    'examples/core/dependency_injection/injector_async.py',
    'examples/core/dependency_injection/injector_providers.py',
    'examples/pipeline_dsl/pipeline_hello_world.py',
    'examples/data_platform/ingestion/connectors/dataframe.py',
    'examples/data_platform/ingestion/connectors/rdbms.py',
    'examples/data_platform/orchestration/web_flask.py',
)
