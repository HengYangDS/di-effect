"""Service definitions for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

import functools
from typing import Optional

from di_effect_core.markers.injection import Inject
from di_effect_adapters.db.sql_builder import append_where_clause
from di_effect_adapters.db.sql_builder import build_select_sql
from di_effect_adapters.db.sql_builder import build_where_equal
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


class DatabaseConfig:
    """Database configuration."""

    def __init__(self, host: str, port: int, database: str) -> None:
        self.host = host
        self.port = port
        self.database = database

    def __repr__(self) -> str:
        return f'DatabaseConfig(host={self.host}, port={self.port}, db={self.database})'


class DatabaseConnection:
    """Database connection (expensive to create)."""

    def __init__(self, config: DatabaseConfig) -> None:
        """Create connection from config."""
        self.config = config
        self.connected = False
        _output().info(
            'database_connection_created',
            host=config.host,
            port=config.port,
        )

    def connect(self) -> None:
        """Establish connection."""
        if not self.connected:
            _output().info('database_connection_connect', database=self.config.database)
            self.connected = True

    def query(self, sql: str) -> str:
        """Execute a query."""
        if not self.connected:
            self.connect()
        return f'Result from {self.config.database}: {sql}'


class Cache:
    """In-memory cache."""

    def __init__(self, max_size: int = 1000) -> None:
        self.max_size = max_size
        self.data = {}
        _output().info('cache_created', max_size=max_size)

    def get(self, key: str) -> Optional[str]:
        """Get value from cache."""
        return self.data.get(key)

    def set(self, key: str, value: str) -> None:
        """Set value in cache."""
        if len(self.data) < self.max_size:
            self.data[key] = value


class DataService:
    """Service that uses both database and cache."""

    def __init__(self, db: Inject[DatabaseConnection], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache
        _output().info('data_service_created')

    def get_data(self, key: str) -> str:
        """Get data with cache-aside pattern."""
        cached = self.cache.get(key)
        if cached:
            _output().info('data_service_cache_hit', key=key)
            return cached

        _output().info('data_service_cache_miss', key=key)
        sql = append_where_clause(
            build_select_sql('data', ['*']),
            [build_where_equal('key', placeholder=repr(key))],
        )
        result = self.db.query(sql)
        self.cache.set(key, result)
        return result


class ConnectionPool:
    """Simple connection pool placeholder."""

    def __init__(self, host: str, port: int, max_connections: int) -> None:
        self.host = host
        self.port = port
        self.max_connections = max_connections
        _output().info(
            'connection_pool_created',
            host=host,
            port=port,
            max_connections=max_connections,
        )


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.injector_providers')
