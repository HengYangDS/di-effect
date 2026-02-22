"""Solutions Layer: Factor Calculation Scheduler with DI.

Architecture Layer: Solutions (Application Scenarios)
Scenario: Daily factor calculation orchestration for quantitative platform
Reference: ADR-012 (DI boundaries), ADR-023 (Effect boundaries)

This example demonstrates a realistic quantitative data platform orchestration:
- Task scheduling with dependency injection
- Multi-stage factor calculation pipeline
- Error handling with Result[E,T] monad
- Resource management (database, cache, storage)
- Graceful degradation and retry logic

Run: python -m examples.orchestration.factor_scheduler
"""

# ============================================================================
# Imports
# ============================================================================

import time
from datetime import date
from typing import Any
from typing import Dict
from typing import List

from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Domain Types
# ============================================================================


@frozen
class FactorConfig:
    """Configuration for factor calculation.

    Attributes:
        universe: Stock universe (e.g., 'hs300', 'zz500', 'all_a_share').
        factors: List of factor names to calculate (e.g., ['momentum', 'value']).
        lookback_days: Historical data window (e.g., 20 for 20-day momentum).
        target_date: Calculation target date (e.g., '2024-01-15').
    """

    universe: str
    factors: List[str]
    lookback_days: int
    target_date: date


@frozen
class FactorResult:
    """Result of factor calculation.

    Attributes:
        factor_name: Name of the calculated factor (e.g., 'momentum_20d').
        stock_count: Number of stocks processed.
        calculation_time_ms: Time taken for calculation in milliseconds.
        status: Calculation status ('success', 'partial_success', 'failed').
    """

    factor_name: str
    stock_count: int
    calculation_time_ms: float
    status: str


# ============================================================================
# Infrastructure Services
# ============================================================================


class DatabaseConnection:
    """Database connection for historical data.

    Simulates connection to time-series database (e.g., DolphinDB, ClickHouse).
    In production, this would be a real connection pool with retry logic.
    """

    def __init__(self) -> None:
        """Initialize database connection."""
        self.connection_id = f'db_conn_{id(self)}'
        print(f'[DatabaseConnection] Initialized: {self.connection_id}')

    def query_ohlcv(
        self, universe: str, start_date: date, end_date: date
    ) -> Result[str, Dict[str, Any]]:
        """Query OHLCV (Open, High, Low, Close, Volume) data.

        Args:
            universe: Stock universe filter (e.g., 'hs300').
            start_date: Start date for historical data.
            end_date: End date for historical data.

        Returns:
            Result containing OHLCV data dict or error message.

        Example:
            >>> db = DatabaseConnection()
            >>> result = db.query_ohlcv('hs300', date(2024, 1, 1), date(2024, 1, 15))
            >>> result.value['records']
            300
        """
        print(f'[DatabaseConnection] Query OHLCV: {universe} from {start_date} to {end_date}')
        # Simulate query execution time
        time.sleep(0.1)
        return Success(
            value={
                'universe': universe,
                'start_date': str(start_date),
                'end_date': str(end_date),
                'records': 300,  # Simulated record count
            }
        )


class CacheService:
    """Redis cache service for intermediate results.

    Caches calculated factors to avoid redundant computation.
    """

    def __init__(self) -> None:
        """Initialize cache service."""
        self._cache: Dict[str, Any] = {}
        print('[CacheService] Initialized in-memory cache')

    def get(self, key: str) -> Result[str, Any]:
        """Get value from cache.

        Args:
            key: Cache key (e.g., 'factor:momentum_20d:2024-01-15').

        Returns:
            Result containing cached value or cache miss error.
        """
        if key in self._cache:
            print(f'[CacheService] Cache HIT: {key}')
            return Success(value=self._cache[key])
        print(f'[CacheService] Cache MISS: {key}')
        return Failure(error='cache_miss')

    def set(self, key: str, value: Any, ttl_seconds: int = 3600) -> Result[str, None]:
        """Set value in cache with TTL.

        Args:
            key: Cache key.
            value: Value to cache.
            ttl_seconds: Time-to-live in seconds (default: 1 hour).

        Returns:
            Result indicating success or error.
        """
        self._cache[key] = value
        print(f'[CacheService] Cache SET: {key} (TTL: {ttl_seconds}s)')
        return Success(value=None)


class StorageService:
    """Object storage service for final factor files.

    Stores calculated factors to S3/OSS for downstream consumption.
    """

    def __init__(self) -> None:
        """Initialize storage service."""
        self.bucket = 'quant-factors'
        print(f'[StorageService] Initialized bucket: {self.bucket}')

    def upload_factor(
        self, factor_name: str, target_date: date, data: Dict[str, Any]
    ) -> Result[str, str]:
        """Upload factor data to object storage.

        Args:
            factor_name: Factor identifier (e.g., 'momentum_20d').
            target_date: Calculation date.
            data: Factor data to upload.

        Returns:
            Result containing S3 path or error message.

        Example:
            >>> storage = StorageService()
            >>> result = storage.upload_factor('momentum_20d', date(2024, 1, 15), data)
            >>> result.value
            's3://quant-factors/momentum_20d/2024-01-15.parquet'
        """
        path = f's3://{self.bucket}/{factor_name}/{target_date}.parquet'
        print(f'[StorageService] Upload factor: {path} ({len(data)} records)')
        # Simulate upload time
        time.sleep(0.05)
        return Success(value=path)


# ============================================================================
# Business Logic
# ============================================================================


class FactorCalculator:
    """Factor calculation engine.

    Orchestrates factor calculation using injected infrastructure services.
    Demonstrates multi-service dependency injection in business logic.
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
        print('[FactorCalculator] Initialized with 3 injected services')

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

        # Step 1: Check cache
        print(f'\n[FactorCalculator] Calculating {factor_name}...')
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

        # Step 2: Query historical data
        lookback_start = date(config.target_date.year, config.target_date.month, 1)  # Simplified
        data_result = self.db.query_ohlcv(config.universe, lookback_start, config.target_date)
        if data_result.is_failure():
            return Failure(error=f'Database query failed: {data_result.error}')

        # Step 3: Calculate factor (simulated)
        stock_count = data_result.value['records']
        print(f'[FactorCalculator] Computing {factor_name} for {stock_count} stocks...')
        time.sleep(0.2)  # Simulate computation

        factor_data = {
            'factor_name': factor_name,
            'stock_count': stock_count,
            'values': [0.5] * stock_count,  # Simplified factor values
        }

        # Step 4: Upload to storage
        upload_result = self.storage.upload_factor(factor_name, config.target_date, factor_data)
        if upload_result.is_failure():
            return Failure(error=f'Storage upload failed: {upload_result.error}')

        # Step 5: Cache result
        self.cache.set(cache_key, factor_data, ttl_seconds=86400)  # 24h TTL

        elapsed_ms = (time.time() - start_time) * 1000
        return Success(
            value=FactorResult(
                factor_name=factor_name,
                stock_count=stock_count,
                calculation_time_ms=elapsed_ms,
                status='success',
            )
        )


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
        print(f'\n{"=" * 70}')
        print(f'[FactorScheduler] Starting daily job: {config.target_date}')
        print(f'Universe: {config.universe}')
        print(f'Factors: {", ".join(config.factors)}')
        print(f'{"=" * 70}')

        results: List[FactorResult] = []
        errors: List[str] = []

        for factor_name in config.factors:
            result = self.calculator.calculate_factor(factor_name, config)
            if result.is_success():
                results.append(result.value)
            else:
                error_msg = f'{factor_name}: {result.error}'
                errors.append(error_msg)
                print(f'[FactorScheduler] ❌ ERROR: {error_msg}')

        # Summary
        print(f'\n{"=" * 70}')
        print('[FactorScheduler] Job Summary:')
        print(f'  Total factors: {len(config.factors)}')
        print(f'  Success: {len(results)}')
        print(f'  Failed: {len(errors)}')

        for result in results:
            print(
                f'  ✓ {result.factor_name}: '
                f'{result.stock_count} stocks, '
                f'{result.calculation_time_ms:.1f}ms, '
                f'status={result.status}'
            )

        print(f'{"=" * 70}\n')

        if errors:
            return Failure(error=f'Job completed with {len(errors)} error(s): {errors}')

        return Success(value={'results': results, 'errors': errors})


# ============================================================================
# Related Examples
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Previous: examples/quant_scenarios/daily_factor_pipeline.py - Pipeline DSL approach
    Alternative: examples/dsl_and_pipelines/pipeline.py - Compare with pipeline pattern
    See also: examples/advanced_production/monitoring.py - Add observability
    Pattern: Service orchestration with DI - real-world quantitative platform scenario
    """


# ============================================================================
# Main
# ============================================================================


def main() -> int:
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
    """
    print('\n' + '=' * 70)
    print('Factor Calculation Scheduler - Quantitative Platform Orchestration')
    print('=' * 70 + '\n')

    # Step 1: Setup DI container
    print('[Setup] Creating Injector and registering services...')
    injector = Injector()

    # Register infrastructure services as SINGLETONS (shared across requests)
    injector.register(DatabaseConnection, scope=Scope.SINGLETON)
    injector.register(CacheService, scope=Scope.SINGLETON)
    injector.register(StorageService, scope=Scope.SINGLETON)

    # Register business logic services (dependencies auto-injected)
    injector.register(FactorCalculator)
    injector.register(FactorScheduler)

    print('[Setup] ✓ All services registered\n')

    # Step 2: Resolve scheduler (entire dependency tree constructed automatically)
    print('[Setup] Resolving FactorScheduler...')
    scheduler = injector.resolve(FactorScheduler)
    print('[Setup] ✓ Scheduler ready\n')

    # Step 3: Configure and run daily job
    config = FactorConfig(
        universe='hs300',  # CSI 300 Index constituents
        factors=['momentum_20d', 'value_bp', 'volatility_60d'],
        lookback_days=60,
        target_date=date(2024, 1, 15),
    )

    # First run: Calculate factors
    result1 = scheduler.run_daily_job(config)

    # Second run: Demonstrate cache hit
    print('\n[Demo] Running same job again to demonstrate caching...\n')
    result2 = scheduler.run_daily_job(config)

    # Step 4: Handle results
    if result2.is_success():
        print('[Success] ✓ Daily factor calculation job completed successfully!')
        total_time = sum(r.calculation_time_ms for r in result2.value['results'])
        print(f'[Success] Total calculation time: {total_time:.1f}ms')
    else:
        print(f'[Failure] ✗ Job failed: {result2.error}')

    print('\n' + '=' * 70)
    print('[Demo] Example completed')
    print('=' * 70 + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
