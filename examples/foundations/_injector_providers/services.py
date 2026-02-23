"""Service definitions for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.markers.injection import Inject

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
        print(f'  [DatabaseConnection.__init__] Creating connection to {config.host}:{config.port}')

    def connect(self) -> None:
        """Establish connection."""
        if not self.connected:
            print(f'  [DatabaseConnection.connect] Connecting to {self.config.database}...')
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
        print(f'  [Cache.__init__] Created cache with max_size={max_size}')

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
        print('  [DataService.__init__] Service created with db and cache')

    def get_data(self, key: str) -> str:
        """Get data with cache-aside pattern."""
        cached = self.cache.get(key)
        if cached:
            print(f'  [DataService.get_data] Cache HIT for {key}')
            return cached

        print(f'  [DataService.get_data] Cache MISS for {key}')
        result = self.db.query(f'SELECT * FROM data WHERE key = {key}')
        self.cache.set(key, result)
        return result


class ConnectionPool:
    """Simple connection pool placeholder."""

    def __init__(self, host: str, port: int, max_connections: int) -> None:
        self.host = host
        self.port = port
        self.max_connections = max_connections
        print(f'  [Provider] ConnectionPool created: {host}:{port} (max={max_connections})')
