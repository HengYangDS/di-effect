"""Runner for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope
from examples._runtime.output import example_output
from examples.data_platform.orchestration._factor_scheduler.calculator import FactorCalculator
from examples.data_platform.orchestration._factor_scheduler.constants import DEFAULT_FACTORS
from examples.data_platform.orchestration._factor_scheduler.constants import DEFAULT_LOOKBACK_DAYS
from examples.data_platform.orchestration._factor_scheduler.constants import DEFAULT_TARGET_DATE
from examples.data_platform.orchestration._factor_scheduler.constants import DEFAULT_UNIVERSE
from examples.data_platform.orchestration._factor_scheduler.constants import PRINT_WIDTH
from examples.data_platform.orchestration._factor_scheduler.scheduler import FactorScheduler
from examples.data_platform.orchestration._factor_scheduler.services.cache import CacheService
from examples.data_platform.orchestration._factor_scheduler.services.database import (
    DatabaseConnection,
)
from examples.data_platform.orchestration._factor_scheduler.services.storage import StorageService
from examples.data_platform.orchestration._factor_scheduler.types import FactorConfig

# ============================================================================
# Public API
# ============================================================================


def run_factor_scheduler_demo() -> int:
    """Demonstrate factor calculation orchestration with DI.

    This example shows a realistic quantitative platform scenario:
    1. Setup DI container with all infrastructure services
    2. Register business logic services with dependency injection
    3. Run daily factor calculation job
    4. Handle results with Result[E,T] monad

    Key Learning Points:
        - Multi-level dependency injection (Scheduler -> Calculator -> Services)
        - SINGLETON scope for shared infrastructure (DB, Cache, Storage)
        - Result monad for explicit error handling (no exceptions)
        - Separation of concerns (Infrastructure vs Business Logic)
        - Focused testing (swap real services with mocks via DI)

    Production Considerations:
        - Replace simulated services with real implementations
        - Add retry logic for transient failures
        - Implement circuit breaker for service protection
        - Add observability (metrics, tracing, structured logging)
        - Use async/await for concurrent factor calculation

    Result:
        int: Exit code for CLI execution.
    """
    output = example_output('di-effect.examples.factor_scheduler')
    output.section(
        'Factor Calculation Scheduler - Quantitative Platform Orchestration', width=PRINT_WIDTH
    )
    output.blank()

    output.section('Setup: Create Injector and register services', char='-')
    injector = Injector()
    injector.register(DatabaseConnection, scope=Scope.SINGLETON)
    injector.register(CacheService, scope=Scope.SINGLETON)
    injector.register(StorageService, scope=Scope.SINGLETON)
    injector.register(FactorCalculator)
    injector.register(FactorScheduler)

    output.info('All services registered')
    output.blank()

    output.section('Setup: Resolve FactorScheduler', char='-')
    scheduler = injector.resolve(FactorScheduler)
    output.info('Scheduler ready')
    output.blank()

    config = FactorConfig(
        universe=DEFAULT_UNIVERSE,
        factors=DEFAULT_FACTORS,
        lookback_days=DEFAULT_LOOKBACK_DAYS,
        target_date=DEFAULT_TARGET_DATE,
    )

    _ = scheduler.run_daily_job(config)

    output.section('Demo: Run same job again to demonstrate caching', char='-')
    result2 = scheduler.run_daily_job(config)

    if result2.is_success():
        total_time = sum(r.calculation_time_ms for r in result2.value['results'])
        output.info('Daily factor calculation job completed successfully')
        output.info('Total calculation time: {ms:.1f}ms', ms=total_time)
    else:
        output.info('Job failed: {error}', error=result2.error)

    output.section('Example completed', width=PRINT_WIDTH)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Notes:
        Previous: examples/data_platform/quant/daily_factor_pipeline.py - Pipeline DSL approach
        Alternative: examples/pipeline_dsl/pipeline.py - Compare with pipeline pattern
        See also: examples/data_platform/observability/pipeline_monitoring.py - Add observability
        Pattern: Service orchestration with DI - real-world quantitative platform scenario
    """
