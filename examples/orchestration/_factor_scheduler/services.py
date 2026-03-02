"""Infrastructure services for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

import functools
import time
from datetime import date
from typing import Any
from typing import Dict

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_stdlib.logging.output import ConsoleOutput
from examples.orchestration._factor_scheduler.constants import DB_QUERY_SLEEP_S
from examples.orchestration._factor_scheduler.constants import UPLOAD_SLEEP_S

# ============================================================================
# Public API
# ============================================================================


class DatabaseConnection:
    """Database connection for historical data.

    Simulates connection to time-series database (e.g., DolphinDB, ClickHouse). In production, this
    would be a real connection pool with retry logic.
    """

    def __init__(self) -> None:
        """Initialize database connection."""
        self.connection_id = f'db_conn_{id(self)}'
        _output().info(
            '[DatabaseConnection] Initialized: {connection_id}', connection_id=self.connection_id
        )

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
        _output().info(
            '[DatabaseConnection] Query OHLCV: {universe} from {start} to {end}',
            universe=universe,
            start=start_date,
            end=end_date,
        )
        time.sleep(DB_QUERY_SLEEP_S)
        return Success(
            value={
                'universe': universe,
                'start_date': str(start_date),
                'end_date': str(end_date),
                'records': 300,
            }
        )


class CacheService:
    """Redis cache service for intermediate results.

    Caches calculated factors to avoid redundant computation.
    """

    def __init__(self) -> None:
        """Initialize cache service."""
        self._cache: Dict[str, Any] = {}
        _output().info('[CacheService] Initialized in-memory cache')

    def get(self, key: str) -> Result[str, Any]:
        """Get value from cache.

        Args:
            key: Cache key (e.g., 'factor:momentum_20d:2024-01-15').

        Returns:
            Result containing cached value or cache miss error.
        """
        if key in self._cache:
            _output().info('[CacheService] Cache HIT: {key}', key=key)
            return Success(value=self._cache[key])
        _output().info('[CacheService] Cache MISS: {key}', key=key)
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
        _output().info('[CacheService] Cache SET: {key} (TTL: {ttl}s)', key=key, ttl=ttl_seconds)
        return Success(value=None)


class StorageService:
    """Object storage service for final factor files.

    Stores calculated factors to S3/OSS for downstream consumption.
    """

    def __init__(self) -> None:
        """Initialize storage service."""
        self.bucket = 'quant-factors'
        _output().info('[StorageService] Initialized bucket: {bucket}', bucket=self.bucket)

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
        _output().info(
            '[StorageService] Upload factor: {path} ({count} records)', path=path, count=len(data)
        )
        time.sleep(UPLOAD_SLEEP_S)
        return Success(value=path)


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.factor_scheduler')
