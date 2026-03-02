"""Scheduling orchestration for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

import functools
from typing import Dict
from typing import List

from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_stdlib.logging.output import ConsoleOutput
from examples.orchestration._factor_scheduler.calculator import FactorCalculator
from examples.orchestration._factor_scheduler.constants import PRINT_WIDTH
from examples.orchestration._factor_scheduler.types import FactorConfig
from examples.orchestration._factor_scheduler.types import FactorResult

# ============================================================================
# Public API
# ============================================================================


class FactorScheduler:
    """Daily factor calculation scheduler.

    Orchestrates multi-factor calculation jobs with proper error handling. Demonstrates high-level
    business orchestration with DI.
    """

    def __init__(self, calculator: Inject[FactorCalculator]) -> None:
        """Initialize scheduler with injected calculator.

        Args:
            calculator: FactorCalculator (injected with its own dependencies).

        Note:
            Demonstrates nested dependency injection:
            FactorScheduler -> FactorCalculator -> (DB, Cache, Storage)
            Injector resolves the entire dependency tree automatically.
        """
        self.calculator = calculator
        _output().info('[FactorScheduler] Initialized')

    def run_daily_job(self, config: FactorConfig) -> Result[str, Dict[str, List[FactorResult]]]:
        """Run daily factor calculation job for all configured factors.

        Args:
            config: Job configuration with universe, factors, and target date.

        Returns:
            Result containing calculation results or error message.

        Example:
            >>> scheduler = FactorScheduler(calculator)
            >>> config = FactorConfig(
            ...     universe='hs300',
            ...     factors=['momentum_20d', 'value_bp'],
            ...     lookback_days=20,
            ...     target_date=date(2024, 1, 15),
            ... )
            >>> result = scheduler.run_daily_job(config)
            >>> len(result.value['results'])
            2
        """
        output = _output()
        output.blank()
        output.info('=' * PRINT_WIDTH)
        output.info('[FactorScheduler] Starting daily job: {date}', date=config.target_date)
        output.info('Universe: {universe}', universe=config.universe)
        output.info('Factors: {factors}', factors=', '.join(config.factors))
        output.info('=' * PRINT_WIDTH)

        results: List[FactorResult] = []
        errors: List[str] = []

        for factor_name in config.factors:
            result = self.calculator.calculate_factor(factor_name, config)
            if result.is_success():
                results.append(result.value)
            else:
                error_msg = f'{factor_name}: {result.error}'
                errors.append(error_msg)
                output.info('[FactorScheduler] ERROR: {error}', error=error_msg)

        output.blank()
        output.info('=' * PRINT_WIDTH)
        output.info('[FactorScheduler] Job Summary:')
        output.info('  Total factors: {count}', count=len(config.factors))
        output.info('  Success: {count}', count=len(results))
        output.info('  Failed: {count}', count=len(errors))

        for result in results:
            output.info(
                '  - {factor}: {stocks} stocks, {ms:.1f}ms, status={status}',
                factor=result.factor_name,
                stocks=result.stock_count,
                ms=result.calculation_time_ms,
                status=result.status,
            )

        output.info('=' * PRINT_WIDTH)
        output.blank()

        if errors:
            return Failure(error=f'Job completed with {len(errors)} error(s): {errors}')

        return Success(value={'results': results, 'errors': errors})


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.factor_scheduler')
