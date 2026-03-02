"""Runner for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_stdlib.logging.output import ConsoleOutput
from examples.orchestration._factor_scheduler.calculator import FactorCalculator
from examples.orchestration._factor_scheduler.constants import DEFAULT_FACTORS
from examples.orchestration._factor_scheduler.constants import DEFAULT_LOOKBACK_DAYS
from examples.orchestration._factor_scheduler.constants import DEFAULT_TARGET_DATE
from examples.orchestration._factor_scheduler.constants import DEFAULT_UNIVERSE
from examples.orchestration._factor_scheduler.constants import PRINT_WIDTH
from examples.orchestration._factor_scheduler.scheduler import FactorScheduler
from examples.orchestration._factor_scheduler.services import CacheService
from examples.orchestration._factor_scheduler.services import DatabaseConnection
from examples.orchestration._factor_scheduler.services import StorageService
from examples.orchestration._factor_scheduler.types import FactorConfig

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
        - Easy testing (swap real services with mocks via DI)

    Production Considerations:
        - Replace simulated services with real implementations
        - Add retry logic for transient failures
        - Implement circuit breaker for service protection
        - Add observability (metrics, tracing, structured logging)
        - Use async/await for concurrent factor calculation

    Returns:
        int: Exit code for CLI execution.
    """
    output = _output()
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
# Helpers
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Previous: examples/quant_scenarios/daily_factor_pipeline.py - Pipeline DSL approach
    Alternative: examples/dsl_and_pipelines/pipeline.py - Compare with pipeline pattern
    See also: examples/advanced_production/monitoring.py - Add observability
    Pattern: Service orchestration with DI - real-world quantitative platform scenario

    Notes:
        Private helper.
    """


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.factor_scheduler')
