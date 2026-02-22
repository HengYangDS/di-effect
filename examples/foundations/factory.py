"""Tools Layer: Factory Pattern with DI.

Architecture Layer: Tools (Composition Utilities)
Pattern: Factory pattern combined with dependency injection
Reference: ADR-012 (DI boundaries)

Run: python -m examples.foundations.factory
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Protocol
from typing import TypeVar

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Config
# ============================================================================

# Type variables for generic factory pattern
ConfigT = TypeVar('ConfigT')
DatabaseT = TypeVar('DatabaseT')

# ============================================================================
# Abstract Interfaces
# ============================================================================


class DatabaseConfig(Protocol):
    """Database configuration protocol."""

    @property
    def connection_string(self) -> str:
        """Get connection string."""
        ...


class Database(Protocol):
    """Database protocol."""

    def connect(self) -> str:
        """Connect to database."""
        ...

    def query(self, sql: str) -> str:
        """Execute query."""
        ...


# ============================================================================
# Concrete Implementations
# ============================================================================


class PostgresConfig:
    """PostgreSQL configuration."""

    def __init__(self) -> None:
        self._connection_string = 'postgresql://localhost:5432/mydb'

    @property
    def connection_string(self) -> str:
        return self._connection_string


class MySQLConfig:
    """MySQL configuration."""

    def __init__(self) -> None:
        self._connection_string = 'mysql://localhost:3306/mydb'

    @property
    def connection_string(self) -> str:
        return self._connection_string


class PostgresDatabase:
    """PostgreSQL database implementation."""

    def __init__(self, config: Inject[PostgresConfig]) -> None:
        self.config = config
        print(f'[PostgresDB] Created with {config.connection_string}')

    def connect(self) -> str:
        return f'[PostgresDB] Connected to {self.config.connection_string}'

    def query(self, sql: str) -> str:
        return f'[PostgresDB] Executed: {sql}'


class MySQLDatabase:
    """MySQL database implementation."""

    def __init__(self, config: Inject[MySQLConfig]) -> None:
        self.config = config
        print(f'[MySQLDB] Created with {config.connection_string}')

    def connect(self) -> str:
        return f'[MySQLDB] Connected to {self.config.connection_string}'

    def query(self, sql: str) -> str:
        return f'[MySQLDB] Executed: {sql}'


# ============================================================================
# Factory Functions
# ============================================================================


def _create_postgres_database(config: Inject[PostgresConfig]) -> Database:
    """Factory for PostgreSQL database."""
    return PostgresDatabase(config)


def _create_mysql_database(config: Inject[MySQLConfig]) -> Database:
    """Factory for MySQL database."""
    return MySQLDatabase(config)


# ============================================================================
# Service Using Factory
# ============================================================================


class DataService:
    """Service that uses database via factory."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
        print('[DataService] Created')

    def process(self) -> str:
        """Process data."""
        connection = self.db.connect()
        result = self.db.query('SELECT * FROM users')
        return f'{connection}\n  {result}'


# ============================================================================
# Helpers
# ============================================================================


def _create_database_injector(
    config_type: type[ConfigT],
    database_type: type[DatabaseT],
) -> Injector:
    """
    Factory helper to create injector with specific database implementation.

    This eliminates code duplication and demonstrates clean configuration patterns.

    Args:
        config_type: The configuration class type
        database_type: The database implementation type

    Returns:
        Configured Injector instance ready to resolve services
    """
    injector = (
        Injector()
        .register(config_type, scope=Scope.SINGLETON)
        .register(database_type, scope=Scope.SINGLETON)
        .register(
            Database,
            factory=lambda: injector.resolve(database_type),
            scope=Scope.SINGLETON,
        )
        .register(DataService, scope=Scope.SINGLETON)
    )
    return injector


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate factory pattern with DI."""
    print('=' * 70)
    print('Tools Layer: Factory Pattern with DI')
    print('=' * 70)
    print()

    # Example 1: PostgreSQL implementation using factory lambda
    print('Example 1: Using PostgreSQL via Factory Lambda')
    print('-' * 70)
    injector_pg = _create_database_injector(PostgresConfig, PostgresDatabase)
    service_pg = injector_pg.resolve(DataService)
    print(f'Result:\n  {service_pg.process()}')
    print()

    # Example 2: MySQL implementation using factory lambda
    print('Example 2: Using MySQL via Factory Lambda')
    print('-' * 70)
    injector_my = _create_database_injector(MySQLConfig, MySQLDatabase)
    service_my = injector_my.resolve(DataService)
    print(f'Result:\n  {service_my.process()}')
    print()

    # Example 3: Switching implementations at configuration time
    print('Example 3: Runtime Configuration')
    print('-' * 70)
    print('  ✓ Same DataService code (depends on Database protocol)')
    print('  ✓ Different database implementations (PostgreSQL vs MySQL)')
    print('  ✓ Configured via register(Protocol, factory=lambda: ...)')
    print('  ✓ Factory lambda resolves concrete implementation')
    print()

    print('=' * 70)
    print('[OK] Factory Pattern with DI Demonstrated')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  1. Use Protocol types for abstractions (Database, DatabaseConfig)')
    print('  2. Use fluent API for clean injector configuration')
    print('  3. Use register(Protocol, factory=lambda: injector.resolve(Concrete))')
    print('  4. Extract common configuration patterns into helper functions')
    print('  5. Services depend on protocols, not concrete implementations')
    print('  6. Easy to swap implementations without changing service code')
    print('  7. Configuration helpers eliminate code duplication')
    print()
    print('Next: markers_advanced.py')
    print('=' * 70)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
