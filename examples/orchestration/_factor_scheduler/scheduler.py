"""Scheduling orchestration for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

from examples.orchestration._factor_scheduler.calculator import FactorCalculator
from examples.orchestration._factor_scheduler.constants import PRINT_WIDTH
from examples.orchestration._factor_scheduler.types import FactorConfig
from examples.orchestration._factor_scheduler.types import FactorResult

# ============================================================================
# Public API
# ============================================================================


class FactorScheduler:
    """Daily factor calculation scheduler.

    Orchestrates multi-factor calculation jobs with proper error handling.
    Demonstrates high-level business orchestration with DI.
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
        print('[FactorScheduler] Initialized')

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
        print(f'\n{"=" * PRINT_WIDTH}')
        print(f'[FactorScheduler] Starting daily job: {config.target_date}')
        print(f'Universe: {config.universe}')
        print(f'Factors: {", ".join(config.factors)}')
        print(f'{"=" * PRINT_WIDTH}')

        results: List[FactorResult] = []
        errors: List[str] = []

        for factor_name in config.factors:
            result = self.calculator.calculate_factor(factor_name, config)
            if result.is_success():
                results.append(result.value)
            else:
                error_msg = f'{factor_name}: {result.error}'
                errors.append(error_msg)
                print(f'[FactorScheduler] ERROR: {error_msg}')

        print(f'\n{"=" * PRINT_WIDTH}')
        print('[FactorScheduler] Job Summary:')
        print(f'  Total factors: {len(config.factors)}')
        print(f'  Success: {len(results)}')
        print(f'  Failed: {len(errors)}')

        for result in results:
            print(
                f'  - {result.factor_name}: '
                f'{result.stock_count} stocks, '
                f'{result.calculation_time_ms:.1f}ms, '
                f'status={result.status}'
            )

        print(f'{"=" * PRINT_WIDTH}\n')

        if errors:
            return Failure(error=f'Job completed with {len(errors)} error(s): {errors}')

        return Success(value={'results': results, 'errors': errors})
