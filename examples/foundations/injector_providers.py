"""
Injector Providers - Factory Functions as Providers

This example demonstrates the Provider pattern in dependency injection:
- Using factory functions to create instances
- Lazy initialization with providers
- Provider dependencies
- Configuration-based object creation

Run: python -m examples.foundations.injector_providers
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Service Definitions
# ============================================================================


class DatabaseConfig:
    """Database configuration."""

    def __init__(self, host: str, port: int, database: str):
        self.host = host
        self.port = port
        self.database = database

    def __repr__(self):
        return f'DatabaseConfig(host={self.host}, port={self.port}, db={self.database})'


class DatabaseConnection:
    """Database connection (expensive to create)."""

    def __init__(self, config: DatabaseConfig):
        """Create connection from config."""
        self.config = config
        self.connected = False
        print(f'  [DatabaseConnection.__init__] Creating connection to {config.host}:{config.port}')

    def connect(self):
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

    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.data = {}
        print(f'  [Cache.__init__] Created cache with max_size={max_size}')

    def get(self, key: str) -> Optional[str]:
        """Get value from cache."""
        return self.data.get(key)

    def set(self, key: str, value: str):
        """Set value in cache."""
        if len(self.data) < self.max_size:
            self.data[key] = value


class DataService:
    """Service that uses both database and cache."""

    def __init__(self, db: Inject[DatabaseConnection], cache: Inject[Cache]):
        self.db = db
        self.cache = cache
        print('  [DataService.__init__] Service created with db and cache')

    def get_data(self, key: str) -> str:
        """Get data with cache-aside pattern."""
        # Try cache first
        cached = self.cache.get(key)
        if cached:
            print(f'  [DataService.get_data] Cache HIT for {key}')
            return cached

        # Cache miss - query database
        print(f'  [DataService.get_data] Cache MISS for {key}')
        result = self.db.query(f'SELECT * FROM data WHERE key = {key}')
        self.cache.set(key, result)
        return result


# ============================================================================
# Provider Functions
# ============================================================================


def provide_database_config() -> DatabaseConfig:
    """
    Provider function for DatabaseConfig.

    This is a simple provider that returns a configured instance.
    In real applications, this might read from environment variables
    or configuration files.
    """
    print('[Provider] Creating DatabaseConfig...')
    return DatabaseConfig(
        host='localhost',
        port=5432,
        database='production_db',
    )


def provide_database_connection(config: Inject[DatabaseConfig]) -> DatabaseConnection:
    """
    Provider function for DatabaseConnection.

    This provider has dependencies (config) that will be injected.
    The connection is created lazily when first requested.
    """
    print('[Provider] Creating DatabaseConnection...')
    conn = DatabaseConnection(config)
    conn.connect()  # Establish connection immediately
    return conn


def provide_cache() -> Cache:
    """
    Provider function for Cache.

    This provider creates a cache with custom configuration.
    """
    print('[Provider] Creating Cache...')
    return Cache(max_size=500)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate provider pattern."""

    print('=' * 70)
    print('Injector Providers - Factory Functions')
    print('=' * 70)
    print()

    # =========================================================================
    # Example 1: Basic Provider Registration
    # =========================================================================

    print('[Example 1] Basic provider registration')
    print('-' * 70)

    injector = (
        Injector()
        # Register providers (factory functions)
        .register(DatabaseConfig, factory=provide_database_config, scope=Scope.SINGLETON)
        .register(DatabaseConnection, factory=provide_database_connection, scope=Scope.SINGLETON)
        .register(Cache, factory=provide_cache, scope=Scope.SINGLETON)
        # Register regular services
        .register(DataService, scope=Scope.SINGLETON)
    )

    print('  Registered 3 providers + 1 service')
    print()

    # First resolution - providers are called
    print('  First resolution of DataService:')
    service1 = injector.resolve(DataService)
    print(f'  Got service: {service1}')
    print()

    # Second resolution - SINGLETON, so providers not called again
    print('  Second resolution of DataService:')
    service2 = injector.resolve(DataService)
    print(f'  Got service: {service2}')
    print(f'  Same instance? {service1 is service2}')
    print()

    # =========================================================================
    # Example 2: Using the Service
    # =========================================================================

    print('[Example 2] Using service with providers')
    print('-' * 70)

    service = injector.resolve(DataService)
    print('  First query (cache miss):')
    result1 = service.get_data('user:123')
    print(f'    Result: {result1}')
    print()

    print('  Second query (cache hit):')
    result2 = service.get_data('user:123')
    print(f'    Result: {result2}')
    print()

    # =========================================================================
    # Example 3: Transient Providers
    # =========================================================================

    print('[Example 3] TRANSIENT provider (new instance each time)')
    print('-' * 70)

    injector_transient = Injector().register(Cache, factory=provide_cache, scope=Scope.TRANSIENT)

    cache1 = injector_transient.resolve(Cache)
    cache2 = injector_transient.resolve(Cache)

    print(f'  First cache: {cache1}')
    print(f'  Second cache: {cache2}')
    print(f'  Same instance? {cache1 is cache2}')
    print()

    # =========================================================================
    # Example 4: Provider Chains (providers depending on other providers)
    # =========================================================================

    print('[Example 4] Provider chains (provider depends on provider)')
    print('-' * 70)

    class ConnectionPool:
        def __init__(self, host: str, port: int, max_connections: int) -> None:
            self.host = host
            self.port = port
            self.max_connections = max_connections
            print(f'  [Provider] ConnectionPool created: {host}:{port} (max={max_connections})')

    def provide_connection_pool(config: Inject[DatabaseConfig]) -> ConnectionPool:
        """Provider that depends on another provider (DatabaseConfig)."""
        return ConnectionPool(
            host=config.host,
            port=config.port,
            max_connections=10,
        )

    injector_chain = (
        Injector()
        .register(DatabaseConfig, factory=provide_database_config, scope=Scope.SINGLETON)
        .register(ConnectionPool, factory=provide_connection_pool, scope=Scope.SINGLETON)
    )

    print('  Resolving ConnectionPool (will trigger DatabaseConfig provider):')
    pool = injector_chain.resolve(ConnectionPool)
    print(f'  Pool: {pool.host}:{pool.port} with {pool.max_connections} connections')
    print()

    print('=' * 70)
    print('Key Takeaways:')
    print('  1. Providers are factory functions that create instances')
    print('  2. Use register(Type, factory=provider_fn) for lazy initialization')
    print('  3. Providers can have dependencies (Inject[T])')
    print('  4. Provider chains: provider can depend on other providers')
    print('  5. Providers are called lazily when first needed')
    print('  6. SINGLETON providers are called once, TRANSIENT every time')
    print('  7. Providers enable configuration-based object creation')
    print('=' * 70)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
