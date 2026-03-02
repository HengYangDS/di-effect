"""Factor calculation logic for the scheduler example."""

# ============================================================================
# Imports
# ============================================================================

import functools
import time
from datetime import date
from typing import Any
from typing import Dict

from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_stdlib.logging.output import ConsoleOutput
from examples.orchestration._factor_scheduler.constants import CACHE_TTL_SECONDS
from examples.orchestration._factor_scheduler.constants import CALCULATION_SLEEP_S
from examples.orchestration._factor_scheduler.services import CacheService
from examples.orchestration._factor_scheduler.services import DatabaseConnection
from examples.orchestration._factor_scheduler.services import StorageService
from examples.orchestration._factor_scheduler.types import FactorConfig
from examples.orchestration._factor_scheduler.types import FactorResult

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
        """Initialize calculator with injected services.

        Args:
            db: Database connection (injected).
            cache: Cache service (injected).
            storage: Storage service (injected).

        Note:
            All dependencies are resolved automatically by Injector.
            This enables easy testing with mock services.
        """
        self.db = db
        self.cache = cache
        self.storage = storage
        _output().info('[FactorCalculator] Initialized with 3 injected services')

    def calculate_factor(self, factor_name: str, config: FactorConfig) -> Result[str, FactorResult]:
        """Calculate single factor with caching and storage.

        Args:
            factor_name: Factor to calculate (e.g., 'momentum_20d').
            config: Calculation configuration.

        Returns:
            Result containing FactorResult or error message.

        Workflow:
            1. Check cache for existing result
            2. If miss, query historical data from database
            3. Calculate factor (simulated)
            4. Upload result to object storage
            5. Cache result for future queries
        """
        start_time = time.time()
        cache_key = f'factor:{factor_name}:{config.target_date}'

        _output().info('[FactorCalculator] Calculating {factor}...', factor=factor_name)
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
        _output().info(
            '[FactorCalculator] Computing {factor} for {count} stocks...',
            factor=factor_name,
            count=stock_count,
        )
        time.sleep(CALCULATION_SLEEP_S)

        factor_data: Dict[str, Any] = {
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


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.factor_scheduler')
