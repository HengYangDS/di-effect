"""Factor calculation logic for the scheduler example."""

# ============================================================================
# Imports
# ============================================================================

import time
from datetime import date
from typing import Any

from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from examples._runtime.output import example_output
from examples.data_platform.orchestration._factor_scheduler.constants import CACHE_TTL_SECONDS
from examples.data_platform.orchestration._factor_scheduler.constants import CALCULATION_SLEEP_S
from examples.data_platform.orchestration._factor_scheduler.services.cache import CacheService
from examples.data_platform.orchestration._factor_scheduler.services.database import (
    DatabaseConnection,
)
from examples.data_platform.orchestration._factor_scheduler.services.storage import StorageService
from examples.data_platform.orchestration._factor_scheduler.types import FactorConfig
from examples.data_platform.orchestration._factor_scheduler.types import FactorResult

# ============================================================================
# Public API
# ============================================================================


class FactorCalculator:
    """Factor calculation engine.

    Orchestrates factor calculation using injected infrastructure services. Demonstrates multi-
    service dependency injection in business logic.
    """

    def __init__(
        self,
        db: Inject[DatabaseConnection],
        cache: Inject[CacheService],
        storage: Inject[StorageService],
    ) -> None:
        """Initialize calculator with automatically resolved infrastructure services."""
        self.db = db
        self.cache = cache
        self.storage = storage
        example_output('di-effect.examples.factor_scheduler').info(
            '[FactorCalculator] Initialized with 3 injected services'
        )

    def calculate_factor(self, factor_name: str, config: FactorConfig) -> Result[str, FactorResult]:
        """Calculate single factor with caching and storage.

        Inputs:
            factor_name (str): Factor to calculate (e.g., 'momentum_20d').
            config (FactorConfig): Calculation configuration.

        Result:
            Result[str, FactorResult]: Result containing the calculated factor or an error message.

        Workflow:
            1. Check cache for existing result
            2. If miss, query historical data from database
            3. Calculate factor (simulated)
            4. Upload result to object storage
            5. Cache result for future queries
        """
        start_time = time.time()
        cache_key = f'factor:{factor_name}:{config.target_date}'

        example_output('di-effect.examples.factor_scheduler').info(
            '[FactorCalculator] Calculating {factor}...', factor=factor_name
        )
        cache_result = self.cache.get(cache_key)
        if cache_result.is_success():
            elapsed_ms = (time.time() - start_time) * 1000
            return Success(
                value=FactorResult(
                    factor_name=factor_name,
                    stock_count=cache_result.value['stock_count'],
                    calculation_time_ms=elapsed_ms,
                    status='cached',
                )
            )

        lookback_start = date(config.target_date.year, config.target_date.month, 1)
        data_result = self.db.query_ohlcv(config.universe, lookback_start, config.target_date)
        if data_result.is_failure():
            return Failure(error=f'Database query failed: {data_result.error}')

        stock_count = data_result.value['records']
        example_output('di-effect.examples.factor_scheduler').info(
            '[FactorCalculator] Computing {factor} for {count} stocks...',
            factor=factor_name,
            count=stock_count,
        )
        time.sleep(CALCULATION_SLEEP_S)

        factor_data: dict[str, Any] = {
            'factor_name': factor_name,
            'stock_count': stock_count,
            'values': [0.5] * stock_count,
        }

        upload_result = self.storage.upload_factor(factor_name, config.target_date, factor_data)
        if upload_result.is_failure():
            return Failure(error=f'Storage upload failed: {upload_result.error}')

        self.cache.set(cache_key, factor_data, ttl_seconds=CACHE_TTL_SECONDS)

        elapsed_ms = (time.time() - start_time) * 1000
        return Success(
            value=FactorResult(
                factor_name=factor_name,
                stock_count=stock_count,
                calculation_time_ms=elapsed_ms,
                status='success',
            )
        )
