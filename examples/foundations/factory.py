"""Tools Layer: Factory Pattern with DI.

Architecture Layer: Tools (Composition Utilities)
Pattern: Factory pattern combined with dependency injection
Reference: ADR-012 (DI boundaries)

Run: python -m examples.foundations.factory
"""

from typing import Protocol

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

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


def create_postgres_database(config: Inject[PostgresConfig]) -> Database:
    """Factory for PostgreSQL database."""
    return PostgresDatabase(config)


def create_mysql_database(config: Inject[MySQLConfig]) -> Database:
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
# Main
# ============================================================================


def main() -> None:
    """Demonstrate factory pattern with DI."""
    print('=' * 70)
    print('Tools Layer: Factory Pattern with DI')
    print('=' * 70)
    print()

    # Example 1: PostgreSQL implementation using factory lambda
    print('Example 1: Using PostgreSQL via Factory Lambda')
    print('-' * 70)
    injector_pg = Injector()
    injector_pg.register(PostgresConfig, scope=Scope.SINGLETON)
    injector_pg.register(PostgresDatabase, scope=Scope.SINGLETON)
    # Register Database protocol using factory lambda
    injector_pg.register(
        Database,
        factory=lambda: injector_pg.resolve(PostgresDatabase),
        scope=Scope.SINGLETON,
    )
    injector_pg.register(DataService)

    service_pg = injector_pg.resolve(DataService)
    print(f'Result:\n  {service_pg.process()}')
    print()

    # Example 2: MySQL implementation using factory lambda
    print('Example 2: Using MySQL via Factory Lambda')
    print('-' * 70)
    injector_my = Injector()
    injector_my.register(MySQLConfig, scope=Scope.SINGLETON)
    injector_my.register(MySQLDatabase, scope=Scope.SINGLETON)
    # Register Database protocol using factory lambda
    injector_my.register(
        Database,
        factory=lambda: injector_my.resolve(MySQLDatabase),
        scope=Scope.SINGLETON,
    )
    injector_my.register(DataService)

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
    print('  2. Register concrete implementations first')
    print('  3. Use register(Protocol, factory=lambda: injector.resolve(Concrete))')
    print('  4. Factory lambda resolves dependencies automatically')
    print('  5. Services depend on protocols, not concrete implementations')
    print('  6. Easy to swap implementations without changing service code')
    print()
    print('Next: markers_advanced.py')
    print('=' * 70)


if __name__ == '__main__':
    main()
